"""pose_correct on a toy textured table: injected in-plane drift (x, y, yaw) + z/tilt error is reduced.  python tests/test_pose_correct.py"""
from __future__ import annotations

import sys
from pathlib import Path
from types import SimpleNamespace

import pytest
cv2 = pytest.importorskip("cv2")                                       # cv2 is missing or built for another numpy on some machines
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from foodscan.pose_correct import pose_correct  # noqa: E402

W, H, DW, DH = 640, 480, 160, 120


def _look(c, tgt):   # OpenCV camera-to-world, +Y up world
    z = tgt - c; z /= np.linalg.norm(z); x = np.cross(z, [0, 1.0, 0]); x /= np.linalg.norm(x)
    T = np.eye(4); T[:3, :3] = np.stack([x, np.cross(z, x), z], 1); T[:3, 3] = c
    return T


class _Frame:
    def __init__(self, i, T_true, tex):
        self.index, self.T_cw, self.rgb_size = i, T_true, (W, H)
        K = np.array([[600.0, 0, W / 2], [0, 600.0, H / 2], [0, 0, 1]])
        self.K_depth = np.array([[150.0, 0, DW / 2], [0, 150.0, DH / 2], [0, 0, 1]])
        def render(w, h, Kc):
            v, u = np.mgrid[0:h, 0:w]
            d = np.stack([(u - Kc[0, 2]) / Kc[0, 0], (v - Kc[1, 2]) / Kc[1, 1], np.ones_like(u, float)], -1) @ T_true[:3, :3].T
            t = -T_true[1, 3] / d[..., 1]          # ray hits y = 0
            p = T_true[:3, 3] + d * t[..., None]
            return t, p
        _, p = render(W, H, K)
        self._rgb = cv2.remap(tex, ((p[..., 0] + 0.5) * 1000).astype(np.float32), ((p[..., 2] + 0.5) * 1000).astype(np.float32),
                              cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
        self._d, _ = render(DW, DH, self.K_depth)

    def rgb(self):
        return np.repeat(self._rgb[..., None], 3, 2)

    def masked_depth(self, min_conf=1, max_depth=0.8):
        return np.where(self._d < max_depth, self._d, 0).astype(np.float32)


def _err(frames, P, gt):   # RMS camera-centre error after a rigid (Kabsch) fit: the gauge is free, relative consistency is what matters
    c = np.array([P[f.index][:3, 3] for f in frames]); g = np.array([gt[f.index][:3, 3] for f in frames])
    c0, g0 = c - c.mean(0), g - g.mean(0)
    U, _, Vt = np.linalg.svd(c0.T @ g0); R = U @ np.diag([1, 1, np.sign(np.linalg.det(U @ Vt))]) @ Vt
    return float(np.sqrt(((c0 @ R - g0) ** 2).sum(1).mean()))


def test_drift_reduced():
    rng = np.random.default_rng(0)
    tex = cv2.GaussianBlur(rng.integers(0, 255, (1000, 1000), dtype=np.uint8), (0, 0), 1.5)
    tex = cv2.normalize(tex, None, 0, 255, cv2.NORM_MINMAX)
    n = 16
    true = {}
    frames = []
    for i in range(n):
        a = 2 * np.pi * i / n
        true[i] = _look(np.array([0.3 * np.cos(a), 0.3, 0.3 * np.sin(a)]), np.zeros(3))
        frames.append(_Frame(i, true[i], tex))
    # drift grows along the orbit: in-plane shift (up to 12 mm), yaw (up to 1.5 deg), z (up to 4 mm)
    drift = {}
    for i, f in enumerate(frames):
        s = i / (n - 1); yaw = np.radians(1.5) * s
        D = np.eye(4); D[:3, :3] = cv2.Rodrigues(np.array([0, yaw, 0.0]))[0]; D[:3, 3] = [0.012 * s, 0.004 * s, -0.008 * s]
        drift[i] = D @ true[i]
        f.T_cw = drift[i]
    P, info = pose_correct(SimpleNamespace(frames=frames), max_views=60)
    e0, e1 = _err(frames, drift, true), _err(frames, P, true)
    print(info["mode"], info.get("n_matches"), f"err {e0 * 1e3:.2f} -> {e1 * 1e3:.2f} mm")
    assert info["mode"] == "feature"
    assert e1 < 0.6 * e0


if __name__ == "__main__":
    test_drift_reduced(); test_gate(); test_carve_shell_override(); test_shell_taper_is_opt_in()


def test_gate(monkeypatch=None):
    import foodscan.pose_correct as pcm
    from foodscan.volume import carve_shell_corrected_ml
    frames = [SimpleNamespace(index=i, T_cw=np.eye(4) * (i + 1)) for i in range(4)]
    orig = {f.index: f.T_cw.copy() for f in frames}
    corr = {i: np.eye(4) * 9 for i in orig}
    scan = SimpleNamespace(frames=frames)
    save = pcm.correct_poses, pcm.feature_correct
    try:
        pcm.correct_poses = lambda s, **k: (corr, {"n_corrected": 4, "n_skipped": 0})
        for finfo, mode in (({"n_matches": 999}, "none"), ({"n_matches": 1000}, "feature"), ({"n_matches": 5000, "skipped": "x"}, "none")):
            pcm.feature_correct = lambda s, P0, **k: (dict(corr), finfo)
            for f in frames:
                f.T_cw = orig[f.index].copy()
            P, info = pcm.pose_correct(scan, max_views=60)
            assert info["mode"] == mode, (finfo, info)
            want = corr if mode == "feature" else orig
            assert all(np.array_equal(P[i], want[i]) for i in orig)
            if mode == "none":
                assert "reason" in info and all(np.array_equal(f.T_cw, orig[f.index]) for f in frames)
    finally:
        pcm.correct_poses, pcm.feature_correct = save
    assert carve_shell_corrected_ml(100.0, 2.0, 0.0) == 100.0 and carve_shell_corrected_ml(100.0, 2.0) < 100.0


def test_carve_shell_override():
    """run_meal carve shell: None -> default rule (shell default when poses unchanged, 0.0 when the correction applied); an explicit carve_shell_mm always wins."""
    import tempfile
    from pathlib import Path
    import open3d as o3d
    import foodscan.pose_correct as pcm
    import foodscan.run_meal as rm
    from eval.mf3d_to_scan import render_scan
    box = o3d.geometry.TriangleMesh.create_box(0.06, 0.05, 0.04).translate([-0.03, -0.025, 0])
    box.compute_vertex_normals()
    seen = []
    save_c, save_p = rm.carve_shell_corrected_ml, pcm.pose_correct
    rm.carve_shell_corrected_ml = lambda v, m, shell=None, *a: (seen.append(shell), v)[1]
    try:
        with tempfile.TemporaryDirectory() as d:
            render_scan(box, Path(d), "box", {}, "box", np.random.default_rng(0), rgb_w=320, depth_noise=0.002)
            scan = Path(d) / "orbit" / "box"
            pcm.pose_correct = lambda sc, **k: ({f.index: f.T_cw for f in sc.frames}, {"mode": "feature"})
            for pc, shell, want in ((False, None, None), (False, 0.0, 0.0), (True, None, 0.0), (True, 0.7, 0.7)):
                seen.clear()
                rm.run(scan, names=["box"], nutrition=False, poses="arkit", volume="carve", pose_correct=pc, carve_shell_mm=shell, carve_legacy=True)
                assert seen and set(seen) == {want}, (pc, shell, want, seen)
    finally:
        rm.carve_shell_corrected_ml, pcm.pose_correct = save_c, save_p


def test_shell_taper_is_opt_in():
    from foodscan.volume import carve_shell_corrected_ml as f
    assert f(100.0, 4.4) < 100.0 and f(100.0, 4.6) == 100.0                       # default: hard switch at 4.5 mm
    assert f(100.0, 4.4, None, 0.0) == f(100.0, 4.4)
    assert abs(f(100.0, 4.49, None, 1.0) - f(100.0, 4.51, None, 1.0)) < 0.1        # taper: continuous across 4.5
    assert f(100.0, 3.4, None, 1.0) == f(100.0, 3.4) and f(100.0, 5.6, None, 1.0) == 100.0
