"""The smoke-test mesh check (tools.s3deasy_meshcheck) on synthetic meshes."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools import s3deasy_meshcheck as MC  # noqa: E402


def icosphere_like(n=200, seed=0):
    """A closed convex mesh: the convex hull faces of random points on a sphere, via a simple lat-long grid."""
    th, ph = np.meshgrid(np.linspace(0.1, np.pi - 0.1, 12), np.linspace(0, 2 * np.pi, 20, endpoint=False), indexing="ij")
    v = np.stack([np.sin(th) * np.cos(ph), np.cos(th), np.sin(th) * np.sin(ph)], -1).reshape(-1, 3)
    faces = []
    for i in range(11):
        for j in range(20):
            a, b, c, d = i * 20 + j, i * 20 + (j + 1) % 20, (i + 1) * 20 + j, (i + 1) * 20 + (j + 1) % 20
            faces += [[a, c, b], [b, c, d]]
    return v, np.array(faces)


def test_signed_volume_of_a_cube():
    v = np.array([[x, y, z] for x in (0, 1) for y in (0, 1) for z in (0, 1)], float)
    f = np.array([[0, 2, 1], [1, 2, 3], [4, 5, 6], [5, 7, 6], [0, 1, 4], [1, 5, 4], [2, 6, 3], [3, 6, 7], [0, 4, 2], [2, 4, 6], [1, 3, 5], [3, 7, 5]])
    assert abs(MC.signed_volume(v, f)) == np.float64(1.0) or abs(abs(MC.signed_volume(v, f)) - 1.0) < 1e-12


def test_check_one_and_threshold(tmp_path):
    views, out = tmp_path / "views", tmp_path / "out"
    views.mkdir(), out.mkdir()
    v, f = icosphere_like()
    for i in range(20):
        (views / f"gt__s1__i1__f{i:06d}.npz").write_bytes(b"x")
        if i < 19:
            np.savez(out / f"gt__s1__i1__f{i:06d}__pm.npz", verts=v * 0.03, faces=f, scale=np.array([1.0]), quat=np.zeros(4), trans=np.zeros(3), sec=5.0)
    np.savez(out / "gt__s1__i1__f000019__pm.npz", verts=np.full((10, 3), np.nan), faces=f[:5], scale=np.array([1.0]))
    r = MC.check_one(out / "gt__s1__i1__f000000__pm.npz")
    assert r["ok"] and r["n_faces"] == len(f) and r["raw_ml_signed"] > 0
    assert not MC.check_one(out / "gt__s1__i1__f000019__pm.npz")["ok"]
    assert not MC.check_one(out / "missing.npz")["ok"]
    j = tmp_path / "c.json"
    assert MC.main(["--views", str(views), "--out", str(out), "--min-frac", "0.9", "--json", str(j)]) == 0
    assert json.loads(j.read_text())["summary"]["n_ok"] == 19
    assert MC.main(["--views", str(views), "--out", str(out), "--min-frac", "0.99"]) == 1
