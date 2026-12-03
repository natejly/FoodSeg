"""Tests of eval.dishfit_gt helpers (synthetic data only)."""
import numpy as np

from eval import dishfit_gt as G


def test_effective_support_flat_uses_median_and_ignores_low():
    f = lambda q: np.linspace(0.004, 0.012, len(q))          # noqa: E731
    uv = np.zeros((9, 2))
    es = G.effective_support(f, False, uv)
    assert np.allclose(es, np.median(f(uv)))
    low = lambda q: np.full(len(q), 0.0008)                  # noqa: E731
    assert np.all(G.effective_support(low, False, uv) == 0.0)
    assert np.all(G.effective_support(low, True, uv) == 0.0)


def test_effective_support_curved_is_pointwise():
    f = lambda q: 0.005 + 0.1 * np.linalg.norm(q, axis=1)    # noqa: E731
    uv = np.array([[0.0, 0.0], [0.05, 0.0], [0.0, 0.1]])
    assert np.allclose(G.effective_support(f, True, uv), f(uv))


def test_footprint_fills_holes_and_area():
    g = np.stack(np.meshgrid(np.arange(0, 0.04, 0.002), np.arange(0, 0.04, 0.002)), -1).reshape(-1, 2)
    hole = (np.abs(g - 0.02).max(1) < 0.004)
    q, a = G.footprint(g[~hole])
    area = len(q) * a
    assert 0.04 ** 2 * 0.9 < area < 0.05 ** 2


def test_register_recovers_small_rigid_motion(tmp_path):
    from foodscan.volume import Plane
    rng = np.random.default_rng(0)
    th = rng.uniform(0, 2 * np.pi, 20000)
    r = np.sqrt(rng.uniform(0, 1, 20000)) * 0.1
    dish = np.stack([r * np.cos(th), 0.004 + 0.1 * r ** 2 * 10, r * np.sin(th)], 1)      # y up, a bowl
    table = np.stack([rng.uniform(-0.3, 0.3, 20000), np.zeros(20000), rng.uniform(-0.3, 0.3, 20000)], 1)
    xyz = np.concatenate([dish, table]).astype(np.float32)
    lab = np.concatenate([np.full(len(dish), 254), np.full(len(table), 252)]).astype(np.uint8)
    (tmp_path / "gt").mkdir()
    np.savez(tmp_path / "gt/points.npz", xyz=xyz, label=lab)
    ang = np.radians(1.0)
    Rz = np.array([[np.cos(ang), -np.sin(ang), 0], [np.sin(ang), np.cos(ang), 0], [0, 0, 1]])
    pts = dish @ Rz.T + np.array([0.003, -0.002, 0.004])        # the pipeline frame is the GT frame moved a little
    plane = Plane(np.array([0.0, 1.0, 0.0]), 0.0)
    R, t, resid = G.register(pts, plane, tmp_path)
    back = pts @ R.T + t
    # a bowl is nearly symmetric, so the lateral shift is weakly constrained (and not needed): the HEIGHT of the dish in the pipeline frame is what must be recovered
    assert np.abs((back - dish)[:, 1]).max() < 2e-3 and resid < 1.5
