"""Tests of the diagnosis tool of stage 2c (`eval.s3f_dwdiag`) and of the candidate input (`eval.s3f_shapein`) on synthetic meshes: a double-walled sphere (the constructor of `eval.s3f_dwsynth`) and a single-walled one
are written into a synthetic mirror (a mesh file and its cached fill-based solid, the layout of `$S`), the row of `mesh_row` is read back.  No DEV, TEST or sealed file is read."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from eval import s3dfit_data as D  # noqa: E402
from eval import s3dfit_fit as FIT  # noqa: E402
from eval import s3dfit_synth as SY  # noqa: E402
from eval import s3f_dwdiag as DG  # noqa: E402
from eval import s3f_dwsynth as W  # noqa: E402
from eval import s3f_shapein as SI  # noqa: E402


def write_mesh(root: Path, V, F, name: str) -> Path:
    out = root / "s3deasy" / "sam3d_out"
    out.mkdir(parents=True, exist_ok=True)
    Vf = np.asarray(V, np.float32)
    np.savez(out / name, verts=Vf, faces=np.asarray(F, np.int64), quat=np.array([[1.0, 0.0, 0.0, 0.0]], np.float32), trans=np.zeros((1, 3), np.float32), scale=np.ones((1, 3), np.float32), sec=np.float64(0.0))
    D.SolidCache(root / "s3dfit" / "solidcache").solid(Vf.astype(float), np.asarray(F, np.int64))     # the cached solid, keyed as the runner keys it (float32 vertices as float64)
    return out / name


@pytest.fixture(scope="module")
def rows(tmp_path_factory):
    root = tmp_path_factory.mktemp("mirror")
    sh = SY.SynthShape("sphere", 12.0)
    ov, of = sh.mesh()
    V, F, _ = W.double_wall_mesh(sh, outer_verts=ov)
    r_dw = DG.mesh_row(str(write_mesh(root, V, F, "gt__s998000__i1__f000000__pm.npz")), str(root))
    r_sw = DG.mesh_row(str(write_mesh(root, ov, of, "gt__s998000__i1__f000002__pm.npz")), str(root))
    return r_dw, r_sw


def test_the_row_of_a_double_walled_sphere(rows):
    r, _ = rows
    assert "error" not in r and DG.classify(r) == "closed_double"
    assert r["watertight_merged"] and r["winding_consistent"] and r["n_components"] == 2
    assert 0.4 < r["share_inner"] < 0.6 and r["share_ambiguous"] < 0.05
    assert abs(r["gap_median"] / W.GAP_M - 1.0) < 0.05 and abs(r["gap_mm_sam"] - 1.4) < 0.07                    # the wall gap, measured from the mesh itself (pose scale 1: metres)
    assert 0.9 < r["ratio_lib"] < 0.99 and abs(r["ratio_lib"] - r["pred_ratio_closed"]) < 0.03                    # the library's under-read and its closed-form prediction
    assert r["frac_in_deep"] > 0.95 and r["phi_centroid_sign"] < 0 and r["centroid_in_solid"]                     # the flood fill reaches the interior: read as inside
    assert r["inner_material_side_neg"] > 0.95 and 0.0 < r["inner_cavity_side_pos"] < 1.0                         # the thin positive layer on the cavity side of the inner wall
    assert 0.15 < r["signed_over_solid"] < 0.35                                                                  # the signed-tetrahedra volume is the shell's
    assert abs(r["cand_ratio_lib"] - 1.0) < 0.02 and r["cand_watertight"] and 0.97 < r["cand_rescale"] < 1.03
    assert r["cand_off_median_mm_sam"] < 0.3 and abs(r["cand_off_signed_median_mm_sam"]) < 0.15                  # the candidate is not a dilated or eroded copy of the outer wall
    assert r["solid_over_hull"] > 0.9 and r["ext_max"] == pytest.approx(2 * float(SY.SynthShape("sphere", 12.0).ax[0]), rel=0.01)


def test_the_row_of_a_single_walled_sphere(rows):
    _, r = rows
    assert "error" not in r and DG.classify(r) == "single_wall"
    assert r["share_inner"] < 0.02 and np.isnan(r["gap_median"])
    assert abs(r["ratio_lib"] - 1.0) < 0.03 and abs(r["cand_ratio_lib"] - 1.0) < 0.02
    assert r["cand_off_median_mm_sam"] < 0.3


def test_the_candidate_is_the_surface_of_the_solid_at_the_solids_volume():
    sh = SY.SynthShape("sphere", 12.0)
    V, F, _ = W.double_wall_mesh(sh, outer_verts=sh.mesh()[0])
    ms = W.fill_solid(W.clean(V, F))
    Vs, Fs, info = SI.solid_mesh(ms)
    import trimesh
    m = trimesh.Trimesh(Vs, Fs, process=False)
    assert m.is_watertight and m.volume == pytest.approx(ms.vol_local_m3, rel=1e-9)                              # rescaled to the solid's volume
    Vb, Fb, infob = SI.solid_mesh(ms, binary=True)
    mb = trimesh.Trimesh(Vb, Fb, process=False)
    assert mb.volume == pytest.approx(ms.vol_local_m3, rel=1e-9) and 0.9 < infob["rescale"] < 1.1                # the read-out variant (the filled mask, not the soft occupancy)
    S, info2 = SI.candidate_shape(FIT, ms)
    assert isinstance(S, FIT.Shape) and info2["rescale"] == pytest.approx(info["rescale"])
    assert abs(S.vol_c * S.u ** 3 / ms.vol_local_m3 - 1.0) < 0.02


def test_classify_rules():
    base = {"share_inner": 0.5, "frac_in_deep": 1.0}
    assert DG.classify(base) == "closed_double"
    assert DG.classify({**base, "frac_in_deep": 0.0}) == "open_cavity"
    assert DG.classify({**base, "frac_in_deep": 0.5}) == "other"
    assert DG.classify({**base, "frac_in_deep": float("nan")}) == "other"
    assert DG.classify({**base, "share_inner": 0.01}) == "single_wall"
    assert DG.classify({"error": "x"}) == "error"
    assert DG.classify({"share_inner": float("nan")}) == "other"


def test_area_uniform_samples_and_exact_distances_to_the_triangles_of_the_nearest_sample():
    import trimesh
    from scipy.spatial import cKDTree
    m = trimesh.creation.icosphere(subdivisions=4, radius=1.0)
    V, F = np.asarray(m.vertices), np.asarray(m.faces)
    rng = np.random.RandomState(0)
    P, fi = DG.sample_faces(V, F, np.asarray(m.area_faces), 200000, rng)
    assert abs(np.linalg.norm(P, axis=1).mean() - 1.0) < 2e-3 and np.abs(P.mean(0)).max() < 0.01                  # uniform on the sphere
    w = np.zeros(len(F))
    w[:10] = 1.0
    P2, f2 = DG.sample_faces(V, F, w, 1000, rng)
    assert set(f2) <= set(range(10))                                                                            # only the faces with weight
    tree = cKDTree(P)
    X = rng.normal(size=(500, 3))
    X = 1.05 * X / np.linalg.norm(X, axis=1, keepdims=True)
    dist, sd = DG.dist_to_surface(tree, fi, V, F, np.asarray(m.face_normals), X)
    assert np.abs(dist - 0.05).max() < 2e-3 and (sd > 0).all()                                                  # outside the sphere: positive
    dist2, sd2 = DG.dist_to_surface(tree, fi, V, F, np.asarray(m.face_normals), 0.95 * X / 1.05)
    assert np.abs(dist2 - 0.05).max() < 2e-3 and (sd2 < 0).all()


# ----------------------------------------------------------------------------------------------------------------------------------------------------- the candidate on thin and hollow solids
def make_solid(mat, pitch: float = 1.0):
    """A `MeshSolid` of a voxel mask as `s3dfit_data.solid_from_fill` makes it: soft occupancy 0.5 x (filled + 18-connected erosion)."""
    from scipy import ndimage as ndi
    er = ndi.binary_erosion(mat, ndi.generate_binary_structure(3, 2))
    F = (0.5 * (mat.astype(np.float32) + er.astype(np.float32))).astype(np.float32)
    w = F.astype(float)
    idx = np.argwhere(w > 0)
    return D.MeshSolid(F, np.zeros(3), pitch, float(w.sum()) * pitch ** 3, (idx * w[w > 0][:, None]).sum(0) / w.sum() * pitch)


def rod(radius: float):
    g = np.indices((24, 24, 90)).astype(float)
    return ((g[0] - 11.5) ** 2 + (g[1] - 11.5) ** 2 <= radius ** 2) & (g[2] >= 15) & (g[2] <= 75)


def test_the_uniform_rescale_is_small_for_a_thick_solid_and_the_branches_agree():
    ms = make_solid(rod(5.0))
    V, F, info = SI.solid_mesh(ms)
    Va, Fa, infoa = SI.solid_mesh(ms, match="auto")
    assert info["branch"] == "rescale" and infoa["branch"] == "rescale" and 1.0 < info["rescale"] < SI.K_MAX      # below K_MAX the two constructions are the same
    assert np.allclose(V, Va) and info["watertight"]


def test_a_thin_rod_is_inflated_by_the_uniform_rescale_and_kept_by_the_level_match():
    mat = rod(2.2)
    length = float(mat.any(axis=(0, 1)).sum())
    ms = make_solid(mat)
    V, F, info = SI.solid_mesh(ms)
    assert info["rescale"] > SI.K_MAX and (V.max(0) - V.min(0))[2] > 1.1 * length                              # the rescale lengthens the rod by more than 10 % (the scored solid does not)
    Va, Fa, infoa = SI.solid_mesh(ms, match="auto")
    ext = Va.max(0) - Va.min(0)
    assert infoa["branch"] == "level" and infoa["level"] < 0.5 and abs(infoa["mesh_volume"] / infoa["solid_volume"] - 1.0) < 0.01
    assert abs(ext[2] / length - 1.0) < 0.03 and infoa["watertight"]                                            # the length stays, the volume is the solid's


def test_a_hollow_shell_does_not_break_the_construction():
    g = np.indices((40, 40, 40)).astype(float)
    rr = np.sqrt(((g - 19.5) ** 2).sum(0))
    ms = make_solid((rr <= 14) & (rr >= 12))                                                                    # a leaked fill: the shell of two voxels, no core
    Va, Fa, infoa = SI.solid_mesh(ms, match="auto")
    r = np.linalg.norm(Va - 19.5, axis=1)
    assert infoa["branch"] == "level" and abs(infoa["mesh_volume"] / infoa["solid_volume"] - 1.0) < 0.02 and r.min() > 11.0 and r.max() < 15.0
    V, F, info = SI.solid_mesh(ms)                                                                              # the plain construction runs and is recognisably wrong: a huge rescale
    assert info["rescale"] > 100

