import numpy as np
import pytest

trimesh = pytest.importorskip("trimesh")
pytest.importorskip("scipy")

from eval import poolwide_repair as R  # noqa: E402


def ellipsoid(sub=3, r=0.04, sz=0.7):
    m = trimesh.creation.icosphere(subdivisions=sub, radius=r)
    return np.asarray(m.vertices) * [1, 1, sz], np.asarray(m.faces)


def test_weld_merges_seam_duplicates():
    V, F = ellipsoid()
    # duplicate every vertex per face (OBJ-style), welding must restore the original connectivity
    V2 = V[F].reshape(-1, 3)
    F2 = np.arange(len(V2)).reshape(-1, 3)
    W, G = R.weld(V2, F2)
    assert len(W) == len(V)
    assert R.edge_stats(G)["closed"]


def test_volume_matches_analytic():
    V, F = ellipsoid(sub=4)
    true = 4 / 3 * np.pi * 0.04 * 0.04 * 0.028 * 1e6
    assert R.true_volume_ml(V, F) == pytest.approx(true, rel=0.01)


def test_punched_mesh_is_open_and_fan_cap_closes_it():
    V, F = ellipsoid(sub=3)
    Vp, Fp = R.punch_bottom(V, F, 0.1)
    assert not R.edge_stats(Fp)["closed"]
    V2, F2, info = R.fan_cap(Vp, Fp)
    assert info["closed"] and info["n_loops"] == 1
    # the planar fan cap at the cut plane: volume below the original, and added volume is small and positive
    assert info["volume_ml"] < R.true_volume_ml(V, F)
    assert 0 <= info["added_ml"] < 0.1 * R.true_volume_ml(V, F)


def test_trimesh_fill_holes_only_closes_small_holes():
    # documents why the baseline (weld + fill_holes) cannot repair an underside hole
    V, F = ellipsoid(sub=3)
    Vp, Fp = R.punch_bottom(V, F, 0.1)
    _, _, info = R.weld_fill(Vp, Fp)
    assert not info["closed"]


def test_winding_number_inside_outside():
    V, F = ellipsoid(sub=2)
    w = R.winding_numbers(V, F, np.array([[0, 0, 0], [0.5, 0.5, 0.5]]))
    assert abs(abs(w[0]) - 1) < 1e-6 and abs(w[1]) < 1e-6


def test_winding_method_volume_on_open_mesh_reasonable():
    V, F = ellipsoid(sub=2)
    Vp, Fp = R.punch_bottom(V, F, 0.05)
    _, _, info = R.winding(Vp, Fp, n_grid=24, max_faces=500)
    true = R.true_volume_ml(V, F)
    assert info["closed"] and 0.7 * true < info["volume_ml"] < 1.1 * true


def test_hole_punchers_remove_faces():
    V, F = ellipsoid()
    rng = np.random.default_rng(0)
    Vp, Fp = R.punch_patches(V, F, 3, 0.1, rng)
    assert 0 < len(Fp) < len(F)
