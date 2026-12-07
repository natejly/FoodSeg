"""Tests of stage 2c of track MAIN/s3dfit: the double-wall constructor of the bench's exact shapes (`eval.s3f_dwsynth`), the two readings of a double wall by the fit library (closed: a thin positive layer at the
inner wall, closed form 1 - 0.75 p A_inner / V; open cavity: the shell only), the single-wall candidate input (`eval.s3f_shapein`) and the tables of step B (`eval.s3f_dwsynth_tables`).  Synthetic shapes only; no
mirror, DEV, TEST or sealed file is read."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from eval import s3dfit_fit as FIT  # noqa: E402
from eval import s3dfit_synth as SY  # noqa: E402
from eval import s3f_dwsynth as W  # noqa: E402
from eval import s3f_dwsynth_tables as TB  # noqa: E402
from eval import s3f_shapein as SI  # noqa: E402

GAP = W.GAP_M


@pytest.fixture(scope="module")
def sphere():
    sh = SY.SynthShape("sphere", 20.0)
    ov = sh.mesh()[0]
    a = W.double_wall_mesh(sh, outer_verts=ov)
    b = W.double_wall_mesh(sh, hole_d=W.HOLE_M, outer_verts=ov)
    return sh, a, b


def n_components(m) -> int:
    import trimesh
    return len(trimesh.graph.connected_components(m.face_adjacency, nodes=np.arange(len(m.faces)), min_len=1))


def test_shell_volume_and_wall_gap_of_the_closed_double_wall(sphere):
    sh, (V, F, info), _ = sphere
    ex = W.shell_volume_exact(sh)
    assert abs(info["signed_volume"] / ex - 1.0) < 0.005
    m = W.clean(V, F)
    assert m.is_watertight and m.volume > 0 and n_components(m) == 2                                # two walls, one closed surface each
    g = W.exact_sdf(sh, V)
    inner, outer = g < -0.5 * GAP, g >= -0.5 * GAP
    assert 0.3 < inner.mean() < 0.7                                                                # about half of the vertices are on the inner wall
    assert abs(np.median(-g[inner]) - GAP) < 1e-5 and np.percentile(-g[inner], 95) < GAP + 5e-5       # the wall gap: 1.4 mm to 0.01 mm
    assert np.percentile(np.abs(g[outer]), 95) < 1e-5                                              # the outer wall is the shape's surface


def test_closed_forms_of_the_shell_volume_for_the_rounded_box_and_the_torus():
    for fam in ("box", "torus"):
        sh = SY.SynthShape(fam, 20.0)
        V, F, info = W.double_wall_mesh(sh, outer_verts=sh.mesh()[0])
        assert abs(info["signed_volume"] / W.shell_volume_exact(sh) - 1.0) < 0.005, fam
        assert W.clean(V, F).is_watertight, fam


def test_the_exact_ellipsoid_distance_agrees_with_a_brute_force_search():
    from scipy.spatial import cKDTree
    sh = SY.SynthShape("ellipsoid", 20.0)
    rng = np.random.RandomState(0)
    X = sh.c0 + rng.uniform(-1, 1, (3000, 3)) * sh.ax
    d = W._ellipsoid_dist(X - sh.c0, sh.ax)
    u = rng.normal(size=(300000, 3))
    u /= np.linalg.norm(u, axis=1, keepdims=True)
    db, _ = cKDTree(sh.c0 + u * sh.ax).query(X)
    m = d < 0.003
    assert m.sum() > 200
    diff = np.abs(d[m] - db[m])
    assert np.median(diff) < 2e-6 and diff.max() < 2e-4                                            # the brute force is biased by the sample spacing only
    b, g = sh.sdf(X), W.exact_sdf(sh, X)
    far = np.abs(b) >= W.BAND_M                                                                     # beyond the band of the bound the clamp is the answer (the bound never exceeds the distance)
    assert far.any() and (~far).any() and np.allclose(np.abs(g[far]), W.BAND_M) and np.allclose(np.abs(g[~far]), d[~far])
    assert np.all(np.sign(g) == np.sign(b))


def test_the_snapping_of_node_values_keeps_flat_faces_watertight_after_the_cleaning():
    sh = SY.SynthShape("dome", 20.0)                                                                # the flat base lies exactly on a plane of grid nodes
    V, F, info = W.double_wall_mesh(sh, outer_verts=sh.mesh()[0])
    assert W.clean(V, F).is_watertight and info["level"] == 0.0


def test_the_open_variant_is_one_surface_with_a_channel_at_the_top(sphere):
    sh, _, (V, F, info) = sphere
    m = W.clean(V, F)
    assert m.is_watertight and n_components(m) == 1                                                 # the two walls are joined by the channel
    x, z, ytop = info["site"]
    assert ytop > 0.85 * sh.hi[1] and abs(x) < 2e-3 and abs(z) < 2e-3                              # the top of the sphere
    removed = W.shell_volume_exact(sh) - info["signed_volume"]
    ring = np.pi * (0.5 * W.HOLE_M) ** 2 * GAP                                                      # the channel cuts the top layer of the shell once (the cavity below is empty)
    assert 0.8 * ring < removed < 1.25 * ring


def test_the_library_reads_a_double_wall_in_two_ways(sphere):
    """Closed: the sign layer of Shape (nodes within 0.75 pitch of a wall take their sign from the nearest face normal) leaves a positive layer at the inner wall, volume / V = 1 - 0.75 p A_inner / V; open
    cavity: the flood fill enters the cavity and the library sees the shell only."""
    sh, (V, F, _), (Vb, Fb, _) = sphere
    vtrue = sh.volume_ml * 1e-6
    S1 = FIT.Shape(*sh.mesh())
    ratio1 = S1.vol_c * S1.u ** 3 / vtrue
    ma, mb = W.clean(V, F), W.clean(Vb, Fb)
    Sa, Sb = FIT.Shape(np.asarray(ma.vertices), np.asarray(ma.faces)), FIT.Shape(np.asarray(mb.vertices), np.asarray(mb.faces))
    ra, rb = Sa.vol_c * Sa.u ** 3 / vtrue, Sb.vol_c * Sb.u ** 3 / vtrue
    assert abs(ratio1 - 1.0) < 0.02
    a_in = 4 * np.pi * (float(sh.ax[0]) - GAP) ** 2
    pred = 1.0 - FIT.SDF_BAND * Sa.p * Sa.u * a_in / vtrue
    assert 0.85 < ra < 0.99 and abs(ra - pred) < 0.03, (ra, pred)
    assert 0.05 < rb < 0.30 and rb < 0.5 * ra, rb
    assert 0.8 * W.shell_volume_exact(sh) / vtrue < rb < 1.6 * W.shell_volume_exact(sh) / vtrue
    # the field at the centre: inside for the closed wall, outside for the open one
    c = ((np.asarray(sh.c0) - Sa.c) / Sa.u)[None]
    assert Sa.lookup(c)[0] < 0
    cb = ((np.asarray(sh.c0) - Sb.c) / Sb.u)[None]
    assert Sb.lookup(cb)[0] > 0


def test_the_candidate_of_a_double_walls_own_solid_is_a_single_wall_of_the_right_volume_and_place(sphere):
    sh, (V, F, _), (Vb, Fb, _) = sphere
    vtrue = sh.volume_ml * 1e-6
    R = float(sh.ax[0])
    ms = W.fill_solid(W.clean(V, F))
    assert abs(ms.vol_local_m3 / vtrue - 1.0) < 0.05                                               # the pipeline's fill of the closed double wall is the solid
    Vc, Fc, info = SI.solid_mesh(ms)
    assert info["watertight"] and 0.97 < info["rescale"] < 1.03
    Sc = FIT.Shape(Vc, Fc)
    assert abs(Sc.vol_c * Sc.u ** 3 / ms.vol_local_m3 - 1.0) < 0.02                                # the library's volume of the candidate = the solid's (the gate of run 2)
    r = np.linalg.norm(Vc - np.asarray(sh.c0), axis=1)
    assert abs(np.median(r - R)) < 0.3 * ms.pitch and np.percentile(np.abs(r - R), 95) < 0.6 * ms.pitch      # not a dilated or eroded copy
    assert abs(np.median(r - R)) < 3e-4
    # the variant with the 6 mm channel: the fill may leak at a fine pitch (the cavity stays empty); the candidate is still a surface whose library volume is the SOLID's volume
    msb = W.fill_solid(W.clean(Vb, Fb))
    Vcb, Fcb, infob = SI.solid_mesh(msb)
    Scb = FIT.Shape(Vcb, Fcb)
    assert infob["watertight"] and abs(Scb.vol_c * Scb.u ** 3 / msb.vol_local_m3 - 1.0) < 0.05


def test_the_local_frame_of_the_double_wall_is_the_benchs():
    scene = SY.build_scene("sphere", 5)
    Vl, Fl, T_true = SY.shape_input(scene, "true", 5)
    assert np.abs(W.to_local(scene.mesh[0], scene, T_true) - Vl).max() < 1e-9 * max(1.0, np.abs(Vl).max())


def test_the_tables_pair_arms_on_the_same_scene_cell_and_fit():
    rows = []
    for fam in ("sphere", "box"):
        for seed, vol in ((0, 20.0), (1, 80.0), (2, 200.0)):
            for noise in (1.0, 3.0):
                for fit in ("R1", "R2"):
                    for arm, shift in (("S", 0.0), ("A", 2.0 + seed), ("B", -1.0), ("A@S", 1.0), ("B@S", -0.5), ("CA", 0.25), ("CB", 0.0)):
                        rows.append({"family": fam, "seed": seed, "volume_ml": vol, "cam": "A", "gap": 80, "noise_mm": noise, "band_px": 2 if noise == 1.0 else 4, "arm": arm, "fit": fit,
                                     "outcome_pct": 3.0 + shift, "scale_ratio": 1.0 + 0.01 * shift, "scale_h_ratio": 1.0, "kappa": 1.0, "failed": 0, "res_med_mm": 1.0, "frac_out": 0.1, "s_sil": 0.97})
    df = pd.DataFrame(rows)
    d = TB.fits_only(df)
    m = TB.paired(d, "A", "S", "R1")
    assert len(m) == 12 and np.allclose(m["diff"], 2.0 + m["seed"])
    med, lo, hi = TB.boot_median(m["diff"].values)
    assert lo <= med <= hi and med == pytest.approx(3.0)
    assert (TB.sel(m, "small", 1.0)["volume_ml"] < 40).all() and TB.size_class(40.0) == "medium" and TB.size_class(120.0) == "large"
    md = TB.build(df)
    assert "## B2" in md and "| A - S | R1 | 1 | small |" in md and "## B6" in md


# ----------------------------------------------------------------------------------------------------------------------------------------------------- the offset constructor (the one the runs use)
def test_the_offset_double_wall_has_the_exact_gap_the_shell_volume_and_the_two_topologies():
    for fam in ("sphere", "box", "torus"):
        sh = SY.SynthShape(fam, 20.0)
        mesh = sh.mesh()
        gap = 0.0082 * float((sh.hi - sh.lo).max())
        V, F, info = W.double_wall_offset(sh, mesh, gap)
        m = W.asmesh(V, F)
        assert m.is_watertight and m.is_winding_consistent and n_components(m) == 2 and m.volume > 0, fam
        assert abs(info["signed_volume"] / W.shell_volume_exact(sh, gap) - 1.0) < 0.01, fam
        n0 = len(mesh[0])
        err = np.abs(W.exact_sdf(sh, V[n0:]) + gap)
        assert np.percentile(err, 99) < 1e-6 and np.allclose(V[:n0], mesh[0]), fam                    # the inner wall is exactly `gap` inside, the outer wall is the bench's mesh
        Vb, Fb, infob = W.double_wall_offset(sh, mesh, gap, hole_d=W.HOLE_M)
        mb = W.asmesh(Vb, Fb)
        assert mb.is_watertight and mb.is_winding_consistent and n_components(mb) == 1 and mb.volume > 0, fam      # the walls joined by the channel
        removed = info["signed_volume"] - infob["signed_volume"]
        assert 0.5 * np.pi * (0.5 * W.HOLE_M) ** 2 * gap < removed < 2.0 * np.pi * (0.5 * W.HOLE_M) ** 2 * gap, fam


def test_the_offset_and_the_marching_cubes_constructors_agree():
    sh = SY.SynthShape("sphere", 20.0)
    mesh = sh.mesh()
    Vo, Fo, io = W.double_wall_offset(sh, mesh, GAP)
    Vm, Fm, im = W.double_wall_mesh(sh, outer_verts=mesh[0])
    assert abs(io["signed_volume"] / im["signed_volume"] - 1.0) < 0.01
    So, Sm = FIT.Shape(*[np.asarray(x) for x in (W.asmesh(Vo, Fo).vertices, W.asmesh(Vo, Fo).faces)]), FIT.Shape(np.asarray(W.clean(Vm, Fm).vertices), np.asarray(W.clean(Vm, Fm).faces))
    ro, rm = So.vol_c * So.u ** 3, Sm.vol_c * Sm.u ** 3
    assert abs(ro / rm - 1.0) < 0.03                                                                    # the library reads both alike


def test_the_matched_gap_takes_each_decile_of_the_real_gap_once_per_family_and_scales_with_the_extent():
    for fam in SY.FAMILIES:
        rel = []
        for seed in range(SY.N_SEEDS):
            if SY.block_of(fam, seed) != "A":
                continue
            sc = SY.SynthShape(fam, 30.0)
            g, r = W.gap_of_scene(sc, fam, seed)
            rel.append(r)
            assert g == pytest.approx(r * float((sc.hi - sc.lo).max()))
        assert len(rel) == 10 and sorted(rel) == pytest.approx(sorted(W.GAP_REL_DECILES))
    sc = SY.SynthShape("sphere", 30.0)
    assert W.gap_of_scene(sc, "sphere", 0, "literal")[0] == W.GAP_M


def test_the_library_reads_a_double_wall_of_the_real_relative_gap_like_the_real_meshes():
    """The median real mesh: gap 0.82 % of the extent = 0.66 library pitches; closed meshes are read at 0.80 to 0.94 of the solid, the open ones as the shell (real classes in dw_meshes_tables.md)."""
    sh = SY.SynthShape("sphere", 60.0)
    mesh = sh.mesh()
    gap = 0.0082 * float((sh.hi - sh.lo).max())
    vtrue = sh.volume_ml * 1e-6
    out = {}
    for tag, hole in (("closed", None), ("open", W.HOLE_M)):
        V, F, _ = W.double_wall_offset(sh, mesh, gap, hole_d=hole)
        m = W.asmesh(V, F)
        S = FIT.Shape(np.asarray(m.vertices), np.asarray(m.faces))
        out[tag] = (S.vol_c * S.u ** 3 / vtrue, gap / (S.p * S.u), S.p * S.u)
    assert 0.55 < out["closed"][1] < 0.8                                                                 # gap over library pitch: the median real mesh has 0.66
    a_in = 4 * np.pi * (float(sh.ax[0]) - gap) ** 2
    assert 0.85 < out["closed"][0] < 0.99 and abs(out["closed"][0] - (1.0 - FIT.SDF_BAND * out["closed"][2] * a_in / vtrue)) < 0.03
    assert out["open"][0] < 0.2

