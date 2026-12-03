import numpy as np
import pytest

trimesh = pytest.importorskip("trimesh")
pytest.importorskip("pymeshfix")

from eval import poolwide_patch as P  # noqa: E402
from eval import poolwide_repair as R  # noqa: E402


def write_seamed_obj(path, hole=True):
    m = trimesh.creation.icosphere(subdivisions=3, radius=0.04)
    V, F = np.asarray(m.vertices), np.asarray(m.faces)
    if hole:
        c = V[F].mean(1)
        F = F[~((c[:, 2] < -0.025) & (np.abs(c[:, 0]) < 0.02))]          # a hole on the underside
    # OBJ style: every face has its own vt (seams everywhere) and a vn per vertex
    uv = np.random.default_rng(0).random((len(F) * 3, 2))
    with open(path, "w") as f:
        f.write("mtllib a.mtl\n")
        for v in V:
            f.write("v %.6f %.6f %.6f\n" % tuple(v))
        for u in uv:
            f.write("vt %.5f %.5f\n" % tuple(u))
        for v in V:
            n = v / np.linalg.norm(v)
            f.write("vn %.5f %.5f %.5f\n" % tuple(n))
        f.write("usemtl m\n")
        for i, t in enumerate(F):
            f.write("f " + " ".join(f"{t[k] + 1}/{3 * i + k + 1}/{t[k] + 1}" for k in range(3)) + "\n")
    return V, F


def test_patch_closes_and_keeps_original_faces(tmp_path):
    src, dst = tmp_path / "a.obj", tmp_path / "out" / "a.obj"
    V, F = write_seamed_obj(src)
    assert not R.edge_stats(R.weld(V, F)[1])["closed"]
    rep = P.patch(src, dst)
    assert rep["closed"] and rep["n_new_faces"] > 0 and rep["n_removed_faces"] == 0
    true = 4 / 3 * np.pi * 0.04 ** 3 * 1e6
    assert rep["volume_ml"] == pytest.approx(true, rel=0.08)
    # original face lines (incl. their vt) are still in the output
    a = [l for l in open(src) if l.startswith("f ")]
    b = set(l for l in open(dst) if l.startswith("f "))
    assert all(l in b for l in a)
    # the file re-parses with consistent counts
    m = P.parse_obj(dst)
    assert m["F"][:, :, 0].max() <= len(m["V"])


def test_closed_input_is_unchanged(tmp_path):
    src, dst = tmp_path / "a.obj", tmp_path / "out" / "a.obj"
    write_seamed_obj(src, hole=False)
    rep = P.patch(src, dst)
    assert rep["closed"] and rep["n_new_faces"] == 0
