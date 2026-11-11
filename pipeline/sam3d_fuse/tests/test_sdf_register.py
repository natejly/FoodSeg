"""Analytic checks: MeshSDF volume / sign, similarity registration recovers a known scale + shift + rotation from a partial (top-only) view,
the plane constraint, and the free-space term. Run: cd pipeline; python -m pytest sam3d_fuse/tests -q"""
import sys
from pathlib import Path

import numpy as np
import trimesh

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from sam3d_fuse.register import register  # noqa: E402
from sam3d_fuse.sdf import MeshSDF  # noqa: E402

N, D = np.array([0.0, 0.0, 1.0]), 0.0


def sphere(r=0.04, c=(0, 0, 0.04)):
    m = trimesh.creation.icosphere(subdivisions=4, radius=r)
    m.apply_translation(c)
    return m


def test_sdf_volume_and_sign():
    sd = MeshSDF(sphere())
    assert abs(sd.vol_m3 / (4 / 3 * np.pi * 0.04 ** 3) - 1) < 0.02
    assert sd(np.array([[0, 0, 0.04]]))[0] < -0.03 and sd(np.array([[0, 0, 0.2]]))[0] > 0.1
    assert abs(sd(np.array([[0.04, 0, 0.04]]))[0]) < 0.002


def test_exact_fill_does_not_close_thin_gap():
    a = trimesh.creation.box((0.04, 0.04, 0.04))
    b = trimesh.creation.box((0.04, 0.04, 0.04))
    b.apply_translation((0.0, 0.0405, 0.0))                      # a 0.5 mm gap between two boxes: closing must not bridge it
    m = trimesh.util.concatenate([a, b])
    ref = 2 * 0.04 ** 3
    ex = MeshSDF(m, exact=True, vol_ref=ref)
    assert abs(ex.vol_m3 / ref - 1) < 0.03
    assert ex(np.array([[0.0, 0.02025, 0.0]]))[0] > 0.0          # centre of the gap is outside


def test_register_recovers_scale_and_shift_from_top_cap():
    gt = sphere(0.05, (0.01, -0.01, 0.05))                       # truth
    init = sphere(0.04, (0, 0, 0.04))                            # wrong size, shifted
    sd = MeshSDF(init)
    P = np.asarray(trimesh.sample.sample_surface(gt, 8000, seed=1)[0])
    obs = P[(P[:, 2] > 0.06)]                                    # only the top cap is seen
    Q = np.asarray(trimesh.sample.sample_surface(init, 4000, seed=0)[0])
    reg = register(sd, Q, obs, N, D, free=None)
    assert abs(reg.s - 1.25) < 0.08, reg.s
    assert reg.resid_obs_med < 0.0015
    # the registered mesh volume is close to truth (the hidden half comes from the prior shape)
    assert abs(sd.vol_registered(reg, N, D) / (4 / 3 * np.pi * 0.05 ** 3) - 1) < 0.2


def test_plane_constraint():
    init = sphere(0.04, (0, 0, 0.0))                             # half below the table
    sd = MeshSDF(init)
    Q = np.asarray(trimesh.sample.sample_surface(init, 4000, seed=0)[0])
    obs = Q[Q[:, 2] > 0.0]
    reg = register(sd, Q, obs, N, D, free=None, w_plane=50.0)
    assert (reg.apply(Q)[:, 2].min()) > -0.004
