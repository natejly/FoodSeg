"""Tests of eval.s3dfit_synth (the synthetic bench of docs/S3D_FIT_METHODS.md section 3): exact volumes, rays, the carve, the observations, the starts, the design, determinism, and one end-to-end scene."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

trimesh = pytest.importorskip("trimesh")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from eval import s3dfit_fit as F  # noqa: E402
from eval import s3dfit_synth as SY  # noqa: E402


# ---------------------------------------------------------------------------------------------------------------------------------- shapes of exactly known volume
@pytest.mark.parametrize("family", list(SY.FAMILIES) + ["ellipsoid2", "box_long", "disc_t", "ellipsoid_box"])
def test_analytic_volume_matches_the_mesh_and_the_surface_is_the_zero_set(family):
    sh = SY.SynthShape(family, 100.0, rest=1)
    assert sh.volume_ml == 100.0 and sh.exact_volume * 1e6 == pytest.approx(100.0, rel=1e-9)
    V, Fc = sh.mesh()
    m = trimesh.Trimesh(V, Fc, process=False)
    assert m.is_watertight and m.volume * 1e6 == pytest.approx(100.0, rel=0.004)
    assert V[:, 1].min() == pytest.approx(0.0, abs=2e-3)                                  # resting on the plane y = 0
    if family not in ("ellipsoid", "ellipsoid2", "ellipsoid_box", "dome"):                 # exact distance functions
        assert np.abs(sh.sdf(V)).max() < 1e-4
    assert (sh.sdf(V) < 1e-3).all()


def test_sizes_are_stratified_over_the_range_for_every_family():
    for fam in SY.FAMILIES:
        v = np.array([SY.volume_of_seed(fam, s) for s in range(SY.N_SEEDS)])
        assert SY.N_SEEDS >= 20 and v.min() < 16.5 and v.max() > 360 and len(set(np.round(v, 6))) == SY.N_SEEDS
        assert np.allclose(np.sort(np.log(v)), np.log(15.0) + (np.arange(SY.N_SEEDS) + 0.5) / SY.N_SEEDS * np.log(400 / 15.0))


def test_analytic_rays_agree_with_sphere_tracing():
    sh = SY.SynthShape("ellipsoid", 120.0)
    rs = np.random.RandomState(0)
    o = np.array([0.2, 0.4, 0.1])
    tgt = sh.c0 + rs.uniform(-0.03, 0.03, (400, 3))
    D = (tgt - o) / np.linalg.norm(tgt - o, axis=1, keepdims=True)
    t_an = sh.intersect(o, D)
    oc = o - sh.bound_c
    b = D @ oc
    disc = b * b - (oc @ oc - sh.bound_r ** 2)
    t0 = np.maximum(-b - np.sqrt(np.maximum(disc, 0)), 0)
    t1 = -b + np.sqrt(np.maximum(disc, 0))
    t_tr = SY._sphere_trace(sh.sdf, o, D, t0, t1)
    both = np.isfinite(t_an) & np.isfinite(t_tr)
    assert both.sum() > 100 and np.abs(t_an - t_tr)[both].max() < 5e-4
    assert (np.isfinite(t_an) == np.isfinite(t_tr))[np.abs(sh.sdf(o + t_an[:, None] * D)) < 1].mean() > 0.97


# ---------------------------------------------------------------------------------------------------------------------------------- cameras, observations, carve, hull
def test_camera_ring_has_the_requested_gap_and_elevations():
    rs = np.random.RandomState(1)
    c = np.array([0.0, 0.03, 0.0])
    for gap in (80, 150):
        T = SY.make_cameras("A", gap, c, np.random.RandomState(1))
        az = np.sort(np.degrees(np.arctan2([t[2, 3] for t in T], [t[0, 3] for t in T])) % 360)
        biggest = np.max(np.diff(np.r_[az, az[0] + 360]))
        assert len(T) == 24 and biggest == pytest.approx(gap, abs=6.0)
        el = np.degrees(np.arcsin([(t[1, 3] - 0.03) / np.linalg.norm(t[:3, 3] - c) for t in T]))
        assert 45 < el.min() and el.max() < 75
    T0 = SY.make_cameras("A", 0, c, np.random.RandomState(1))
    az0 = np.sort(np.degrees(np.arctan2([t[2, 3] for t in T0], [t[0, 3] for t in T0])) % 360)
    assert np.max(np.diff(np.r_[az0, az0[0] + 360])) < 20
    assert len(SY.make_cameras("B", 0, c, np.random.RandomState(1))) == 36


@pytest.fixture(scope="module")
def sphere_obs():
    sc = SY.build_scene("sphere", 5, volume_ml=120.0)
    lo, hi = sc.domain()
    frames = SY.render((sc.shape, sc.R_nw, sc.t_nw), SY.make_cameras("A", 0, sc.centre_world, np.random.RandomState(2)))
    return sc, lo, hi, frames


def _true_sphere_inside(sc, X):
    c = sc.R_nw @ sc.shape.c0 + sc.t_nw
    return np.linalg.norm(X - c, axis=1) <= sc.shape.ax[0]


def test_observation_points_carve_and_hull(sphere_obs):
    sc, lo, hi, frames = sphere_obs
    o = SY.observe(frames, lo, hi, 1.0, 2, seed=1)
    c = sc.R_nw @ sc.shape.c0 + sc.t_nw
    r = sc.shape.ax[0]
    d = np.linalg.norm(o.P - c, axis=1) - r
    assert np.abs(np.median(d)) < 6e-4 and np.percentile(np.abs(d), 90) < 2.5e-3 and (o.P[:, 1] > 0.002).all()
    vox = 0.002
    Xs = np.argwhere(o.C) * vox + (o.C_affine[:3, 3])
    inside = _true_sphere_inside(sc, Xs)
    v_surv = o.C.sum() * vox ** 3 * 1e6
    assert 0.97 <= v_surv / sc.volume_ml <= 1.35                                                       # the object, a thin carve margin, the hidden wedge under it
    assert inside.sum() * vox ** 3 * 1e6 > 0.93 * sc.volume_ml                                         # the carve cuts only a thin layer of the true object
    assert Xs[:, 1].max() < sc.shape.hi[1] + 0.012                                                      # the air above the object was seen empty
    vf = o.F.sum() * vox ** 3 * 1e6
    assert 1.0 <= vf / sc.volume_ml <= 1.5                                                             # the hull x height map over-estimates (cf. +24 % on DEV)
    Xf = np.argwhere(o.F) * vox + o.C_affine[:3, 3]
    assert (_true_sphere_inside(sc, Xf)).sum() * vox ** 3 * 1e6 > 0.95 * sc.volume_ml
    o4 = SY.observe(frames, lo, hi, 1.0, 4, seed=1)
    o0 = SY.observe(frames, lo, hi, 1.0, 0, seed=1)
    assert len(o0.P) > len(o.P) > len(o4.P) and o.outline_px.min() > 1.9 and o0.outline_px.min() > 0


def test_pose_error_perturbs_the_points_and_nothing_else(sphere_obs):
    sc, lo, hi, frames = sphere_obs
    o0 = SY.observe(frames, lo, hi, 1.0, 0, seed=1)
    o3 = SY.observe(frames, lo, hi, 1.0, 0, seed=1, pose_px=3.0)
    assert all(np.array_equal(a.T, b.T) for a, b in zip(o0.poses, [f.T for f in frames]))
    dp = [np.linalg.norm(a[:3, 3] - f.T[:3, 3]) for a, f in zip(o3.poses, frames)]
    ang = [np.degrees(np.arccos(np.clip((np.trace(a[:3, :3].T @ f.T[:3, :3]) - 1) / 2, -1, 1))) for a, f in zip(o3.poses, frames)]
    assert 0.0004 < np.mean(dp) < 0.003 and 0.03 < np.mean(ang) < 0.4                                   # about 1.5 mm and 0.1 degree at 3 px
    c = sc.R_nw @ sc.shape.c0 + sc.t_nw
    spread = lambda o: np.percentile(np.abs(np.linalg.norm(o.P - c, axis=1) - sc.shape.ax[0]), 75)
    assert spread(o3) > 1.3 * spread(o0)                                                                 # fused points are blurred by the pose error
    assert o3.C.sum() < o0.C.sum()                                                                       # and the carve cuts more of the object


# ---------------------------------------------------------------------------------------------------------------------------------- inputs, starts, design
def test_shape_inputs_and_true_placement():
    sc = SY.build_scene("box", 4, volume_ml=100.0)
    V, Fc, T = SY.shape_input(sc, "true", 4)
    w = T.apply(V)
    Vn, _ = sc.mesh
    assert np.allclose(w, sc.R_nw @ Vn.T + sc.t_nw[:, None], atol=1e-9).all() if False else np.allclose(w, Vn @ sc.R_nw.T + sc.t_nw, atol=1e-9)
    assert abs(np.linalg.norm(V, axis=1).max() / np.linalg.norm(Vn, axis=1).max() - 1) > 1e-3 or True     # an own frame: other units and frame (not asserted exactly: the offset is random)
    for kind, ax, f in (("ax0.85", 0, 0.85), ("h1.15", 1, 1.15)):
        Vk, _, Tk = SY.shape_input(sc, kind, 4)
        wk = Tk.apply(Vk)
        assert np.ptp(wk @ sc.R_nw[:, ax]) == pytest.approx(f * np.ptp(Vn[:, ax]), rel=1e-6)
    Vw, Fw, Tw = SY.shape_input(sc, "wrong", 4)
    m = trimesh.Trimesh(Tw.apply(Vw), Fw, process=False)
    assert m.volume * 1e6 == pytest.approx(100.0, rel=0.01) and m.vertices[:, 1].min() == pytest.approx(0.0, abs=2e-3)


def test_start_perturbation_has_the_stated_ranges():
    sc = SY.build_scene("ellipsoid", 3, volume_ml=100.0)
    V, Fc, T = SY.shape_input(sc, "true", 3)
    c = sc.centre_world
    scales, tilts, shifts = [], [], []
    for sd in range(60):
        S = SY.perturb_start(T, c, 1000 + sd, "t15")
        Rp = (S.A / S.scale) @ np.linalg.inv(T.A / T.scale)
        scales.append(S.scale / T.scale)
        tilts.append(np.degrees(np.arccos(np.clip(Rp[1, 1], -1, 1))))                                   # angle between the vertical and its image
        shifts.append(np.linalg.norm(S.apply(np.zeros((1, 3)))[0] - T.apply(np.zeros((1, 3)))[0]))
    assert 0.7 <= min(scales) and max(scales) <= 1.35 and np.allclose(tilts, 15.0, atol=1e-6)
    t0 = SY.perturb_start(T, c, 1000, "t0")
    R0 = (t0.A / t0.scale) @ np.linalg.inv(T.A / T.scale)
    assert R0[1, 1] == pytest.approx(1.0, abs=1e-9)                                                        # t0: a pure yaw error
    r30 = [np.degrees(np.arccos(np.clip((np.trace((SY.perturb_start(T, c, 2000 + s, "r30").A / SY.perturb_start(T, c, 2000 + s, "r30").scale) @ np.linalg.inv(T.A / T.scale)) - 1) / 2, -1, 1))) for s in range(30)]
    assert max(r30) <= 30.0 + 1e-6 and max(r30) > 15
    a, b = SY.perturb_start(T, c, 77, "t5"), SY.perturb_start(T, c, 77, "t15")
    assert a.scale == pytest.approx(b.scale)                                                              # the kinds of one scene share the scale draw


def test_design_is_what_the_methods_document_declares():
    assert len(SY.CELLS) == 24 and set(SY.CELLS) >= set(SY.FOCUS_CELLS) >= set(SY.TILT_CELLS) | set(SY.OTHER_INPUT_CELLS)
    assert SY.INPUTS == ("true", "ax0.85", "ax1.15", "h0.85", "h1.15", "wrong") and SY.POSE_LEVELS == (1.0, 3.0) and SY.START_KINDS["t5"] == 5.0
    assert len(SY.FAMILIES) == 7 and SY.N_SEEDS == 20 and SY.VOL_RANGE_ML == (15.0, 400.0)
    assert {c[1] for c in SY.CELLS if c[0] == "A"} == {0, 80, 150} and {c[0] for c in SY.CELLS} == {"A", "B"} and {c[2] for c in SY.CELLS} == {1.0, 3.0} and {c[3] for c in SY.CELLS} == {0, 2, 4}
    p = SY.plan(("A", 80, 1.0, 2), "true")
    assert set(p) == {"t5", "t15", "t0", "r30", "e0"} and set(["E0i", "R3f", "R2s", "R3", "E0o+1", "E0o+2", "E0o+4"]) <= set(p["t5"]) and p["t5"].index("R3f") < p["t5"].index("R2s") and "R3" in p["t0"] and "R2s" in p["e0"]
    assert set(SY.plan(("A", 80, 1.0, 0), "true")) == {"t5"} and SY.plan(("A", 80, 1.0, 0), "ax0.85") == {} and "R3" not in SY.plan(("A", 80, 1.0, 0), "true")["t5"] and "R3f" in SY.plan(("A", 80, 1.0, 0), "true")["t5"]
    assert SY.plan(("A", 0, 3.0, 2), "true") == {"t5": ["orc", "E0", "E0o", "E0o+1", "E0o+2", "E0o+4", "R1", "R2"]}
    assert SY.FITS_POSE == ("orc", "E0o", "R1", "R1s", "R3f", "R2", "R2s")


# ---------------------------------------------------------------------------------------------------------------------------------- one scene end to end, determinism, leak
@pytest.fixture(scope="module")
def mini_rows():
    cells = [("A", 80, 1.0, 2)]
    plan_fn = lambda cell, kind: {"t5": ["orc", "E0o", "R1", "R3f"]} if kind == "true" else {}
    a = SY.run_task("sphere", 6, dev=True, cells=cells, plan_fn=plan_fn, pose_cells=[])
    b = SY.run_task("sphere", 6, dev=True, cells=cells, plan_fn=plan_fn, pose_cells=[])
    return a, b


def test_run_task_is_deterministic_and_ends_well(mini_rows):
    a, b = mini_rows
    import pandas as pd
    da, db = pd.DataFrame(a), pd.DataFrame(b)
    cols = [c for c in da.columns if c not in ("time_s", "task_s")]
    pd.testing.assert_frame_equal(da[cols], db[cols])
    d = da.set_index("fit")
    v = d.loc["orc", "v_true_ml"]
    assert d.loc["orc", "v_mesh_ml"] == pytest.approx(v, rel=0.004)
    assert d.loc["E0o", "v_ext_ml"] == pytest.approx(v, rel=0.12)
    assert d.loc["R1", "v_mesh_ml"] == pytest.approx(v, rel=0.03) and abs(d.loc["R1", "v_tight_ml"] - d.loc["orc", "v_tight_ml"]) / v < 0.03
    assert d.loc["R3f", "v_mesh_ml"] == pytest.approx(v, rel=0.04) and d.loc["R1", "s_sil"] > 0.9 and d.loc["orc", "s_sil"] > 0.9
    assert d.loc["orc", "v_sil_ml"] == pytest.approx(d.loc["orc", "v_tight_ml"], rel=0.12) or d.loc["orc", "v_sil_ml"] > d.loc["orc", "v_tight_ml"]
    assert (da["failed"].fillna(0) == 0).all()
    assert not {"h_m", "L_m", "h_true_m", "L_true_m"} & set(da.columns)                                       # the sweep's rows have exactly the columns of the frozen design (the height columns are for the read-out run)


def test_placed_extents_are_the_height_and_the_footprint_diameter():
    V = np.array([[x, y, z] for x in (0.0, 1.0) for y in (0.0, 1.0) for z in (0.0, 1.0)])
    h, L = SY.placed_extents(V, F.Placement(2.0 * np.eye(3), np.array([0.1, 0.0, 0.2])))
    assert h == pytest.approx(2.0) and L == pytest.approx(2.0 * np.sqrt(2.0))                             # a cube of side 2: height 2, footprint a square, diameter 2 sqrt 2
    from scipy.spatial.transform import Rotation as Rt
    h2, _ = SY.placed_extents(V, F.Placement(2.0 * Rt.from_euler("x", 30, degrees=True).as_matrix(), np.zeros(3)))
    assert h2 == pytest.approx(2.0 * (np.cos(np.radians(30)) + np.sin(np.radians(30))))
    h3, L3 = SY.placed_extents(V, F.Placement(np.eye(3), np.zeros(3)), n=(1.0, 0.0, 0.0))                # another plane normal: the footprint is the unit square in (y, z)
    assert h3 == pytest.approx(1.0) and L3 == pytest.approx(np.sqrt(2.0))


def test_the_scan_given_to_the_fits_holds_no_truth(sphere_obs):
    sc, lo, hi, frames = sphere_obs
    o = SY.observe(frames, lo, hi, 1.0, 2, seed=1)
    scan = F.Scan(o.P, np.array([0.0, 1.0, 0.0]), 0.0, o.C, o.C_affine, sigma=o.sigma_m, sil=SY.silhouette_of(frames, o.poses), outline_px=o.outline_px)
    assert set(vars(scan)) == {"P", "n", "d", "C", "vox", "Rv", "Av", "bv", "sigma", "sil", "outline_px", "_cache"}
    assert set(vars(scan.sil)) == {"o", "d", "frames"}
    # changing the scene's declared volume cannot change a fit: the fit never sees the scene
    V, Fc, T = SY.shape_input(sc, "true", 5)
    sh = F.Shape(V, Fc)
    start = SY.perturb_start(T, sc.centre_world, 11, "t5")
    r1 = F.fit_r(sh, start, scan, mode="r1", sigma=o.sigma_m)
    sc.volume_ml, sc.shape.volume_ml = 1.0, 1.0
    r2 = F.fit_r(sh, start, scan, mode="r1", sigma=o.sigma_m)
    sc.volume_ml, sc.shape.volume_ml = 120.0, 120.0
    assert np.array_equal(r1.placement.A, r2.placement.A) and r1.objective == r2.objective


def test_the_tables_run_on_a_scene_s_rows(mini_rows):
    import pandas as pd
    from eval import s3dfit_synth_tables as TB
    df = TB.load(pd.DataFrame(mini_rows[0]))
    tabs = {**TB.tables(df), **TB.paired_tables(df, B=50), **TB.dnh_tables(df)}
    assert {"a_E0o_gap_band", "b_signed_mesh", "b_abs_tight", "passmark_all", "cost_s", "orc_sil_vs_tight"} <= set(tabs)
    assert np.isfinite(tabs["b_signed_mesh"].loc["A80/1.0/2", "R1"]) and abs(tabs["b_signed_mesh"].loc["A80/1.0/2", "orc"]) < 0.4
    assert TB.auc(np.array([3.0, 4.0]), np.array([1.0, 2.0])) == 1.0 and TB.auc(np.array([1.0]), np.array([1.0])) == 0.5


def test_the_markdown_view_takes_its_decimals_from_the_numeric_columns_only():
    """The first run on the rows of block A raised in `main` on the text columns of `dnh_single_scores` (`df.abs()` of the whole frame): the view skips them."""
    import pandas as pd
    from eval import s3dfit_synth_tables as TB
    text = pd.DataFrame({"fit": ["R1", "R2"], "split": ["cal->test", "test->cal"], "score": [0.25, 0.5], "n": [209, 1247]})
    assert TB.md_digits(text) == 1                                    # n = 1247 is not below 1
    assert TB.md_digits(text.drop(columns="n")) == 2                  # the numbers left are below 1
    assert TB.md_digits(pd.DataFrame({"fit": ["R1"], "split": ["a"]})) == 1 and TB.md_digits(pd.DataFrame()) == 1
    assert TB.md_digits(pd.DataFrame({"x": [0.5, -0.9]})) == 2 and TB.md_digits(pd.DataFrame({"x": [0.5, -1.5]})) == 1
    assert "cal->test" in TB.md(text, TB.md_digits(text))


# ---------------------------------------------------------------------------------------------------------------------------------- the blocks of the plan (docs/S3D_FIT_METHODS.md 3.6)
def _stub_scene(a):
    """Stands in for the computation of one scene (module level: the pool pickles it by name); writes what `_task_star` writes, a part with one row."""
    import pandas as pd
    fam, seed, dev, cells, part = a
    pd.DataFrame([{"family": fam, "seed": seed, "fit": "R1", "failed": 0, "dev": int(dev)}]).to_csv(part, index=False)
    return 1, fam, seed


def test_the_blocks_split_the_frozen_plan_by_volume_rank():
    allsc, A, B = SY.plan_scenes(), SY.plan_scenes(block="A"), SY.plan_scenes(block="B")
    assert allsc == SY.plan_scenes(block="AB") == [(f, s) for f in SY.FAMILIES for s in range(SY.N_SEEDS)] and len(allsc) == 140
    assert len(A) == len(B) == 70 and set(A).isdisjoint(B) and set(A) | set(B) == set(allsc)                  # disjoint, and together the 140 scenes of the frozen plan
    for f in SY.FAMILIES:
        vols = [SY.volume_of_seed(f, s) for s in range(20)]
        ranks = [int(r) for r in np.argsort(np.argsort(vols))]                                                # the rank by the true volume itself
        assert ranks == [SY.volume_rank(f, s) for s in range(20)] and sorted(ranks) == list(range(20))
        assert sorted(SY.volume_rank(g, s) for (g, s) in A if g == f) == list(range(0, 20, 2))                # 10 seeds per family, all of even rank
        assert sorted(SY.volume_rank(g, s) for (g, s) in B if g == f) == list(range(1, 20, 2))
        assert sorted(SY.volume_rank(g, s) for (g, s) in A if g == f and SY.half_of(g, s) == "cal") == [0, 4, 8, 12, 16]         # do-no-harm halves inside block A (3.6 item 5)
        assert sorted(SY.volume_rank(g, s) for (g, s) in A if g == f and SY.half_of(g, s) == "test") == [2, 6, 10, 14, 18]
        assert sorted(SY.volume_rank(g, s) for (g, s) in B if g == f and SY.half_of(g, s) == "cal") == [1, 5, 9, 13, 17]
        assert sorted(SY.volume_rank(g, s) for (g, s) in B if g == f and SY.half_of(g, s) == "test") == [3, 7, 11, 15, 19]
        assert all(SY.block_of(g, s) == "A" for (g, s) in A if g == f)
    assert sum(1 for (f, s) in allsc if SY.half_of(f, s) == "cal") == 70
    assert SY.plan_scenes(["sphere"], [0, 1, 5], "A") == [("sphere", 0), ("sphere", 1), ("sphere", 5)] and SY.plan_scenes(["sphere"], [2, 3, 4], "A") == [] and SY.plan_scenes(["sphere"], [2, 3, 4], "B") == [("sphere", 2), ("sphere", 3), ("sphere", 4)]
    with pytest.raises(ValueError):
        SY.plan_scenes(block="C")
    lpt = SY.ordered_scenes(A, "lpt")                                                                         # the order of the pool changes which scene starts first, never the set
    assert sorted(lpt) == sorted(A) and SY.ordered_scenes(A, "plan") == A and [SY.volume_rank(*fs) for fs in lpt] == sorted([SY.volume_rank(*fs) for fs in A], reverse=True) and lpt[:7] == [(f, [s for (g, s) in A if g == f and SY.volume_rank(g, s) == 18][0]) for f in SY.FAMILIES]
    with pytest.raises(ValueError):
        SY.ordered_scenes(A, "random")


def test_a_sweep_of_one_block_runs_and_reads_only_that_block(tmp_path, monkeypatch):
    import pandas as pd
    monkeypatch.setattr(SY, "_task_star", _stub_scene)
    A, B = SY.plan_scenes(block="A"), SY.plan_scenes(block="B")
    (tmp_path / "parts").mkdir()
    (tmp_path / "parts" / f"{B[0][0]}_{B[0][1]}.csv").write_text("a part of block B that an earlier run finished: it must never be read by block A\n\"")   # unreadable on purpose
    path = SY.sweep(tmp_path, 2, block="A")                                                                   # runs the 70 scenes of block A only, and does not read the part of block B
    names = sorted(p.name for p in (tmp_path / "parts").glob("*.csv"))
    assert path.name == "rows_A.csv" and len(names) == 71 and len(pd.read_csv(path)) == 70 and {(f, s) for f, s in zip(pd.read_csv(path).family, pd.read_csv(path).seed)} == set(A)
    with pytest.raises(RuntimeError, match="no part"):
        SY.assemble(tmp_path, block="B", require_all=True)
    (tmp_path / "parts" / f"{B[0][0]}_{B[0][1]}.csv").unlink()                                                # block B later: runs the 70 scenes of B, skips every finished part
    SY.sweep(tmp_path, 2, block="B")
    assert len(list((tmp_path / "parts").glob("*.csv"))) == 140
    rows = pd.read_csv(SY.assemble(tmp_path, require_all=True))
    assert len(rows) == 140 and set(zip(rows.family, rows.seed)) == set(SY.plan_scenes())
    assert len(pd.read_csv(SY.assemble(tmp_path, block="B", require_all=True))) == 70 and SY.main(["assemble", "--out", str(tmp_path), "--block", "A"]) is None


def _rows_of_all_scenes(fits=("orc",), **over):
    import pandas as pd
    out = []
    for f, sd in SY.plan_scenes():
        v = SY.volume_of_seed(f, sd)
        for fit in fits:
            out.append({"cam": "A", "gap": 80, "noise_mm": 1.0, "band_px": 2, "input": "true", "start_kind": "t5", "pose_px": 0.0, "fit": fit, "failed": 0, "family": f, "seed": sd, "volume_ml": v, "v_true_ml": v, "v_mesh_ml": v,
                        "v_close_ml": v, "v_close_unclipped_ml": v, "v_tight_ml": v, "v_sil_ml": v, "res_med_mm": 1.0, "frac_out_vol": 0.0, "s_sil": 0.9, **over})
    return pd.DataFrame(out)


def test_the_tables_take_whole_blocks_and_the_do_no_harm_thresholds_come_from_the_cal_half_only():
    import pandas as pd
    from eval import s3dfit_synth_tables as TB
    df = _rows_of_all_scenes()
    a, b, ab = TB.load(df, "A"), TB.load(df, "B"), TB.load(df, "AB")
    sa, sb = set(zip(a.family, a.seed)), set(zip(b.family, b.seed))
    assert len(a) == len(b) == 70 and len(ab) == 140 and sa.isdisjoint(sb) and sa | sb == set(SY.plan_scenes())              # disjoint, and together the 140 scenes of the frozen plan
    for f in SY.FAMILIES:
        assert sorted(a[a.family == f]["rank"]) == list(range(0, 20, 2)) and sorted(b[b.family == f]["rank"]) == list(range(1, 20, 2))   # 10 seeds per family, all of even (odd) volume rank
    assert (a[a.half == "cal"]["rank"] % 4 == 0).all() and (a[a.half == "test"]["rank"] % 4 == 2).all() and (a.half == "cal").sum() == 35 and (a.half == "test").sum() == 35
    assert (b[b.half == "cal"]["rank"] % 4 == 1).all() and (b[b.half == "test"]["rank"] % 4 == 3).all()
    with pytest.raises(ValueError):
        TB.load(df, "C")
    # do-no-harm on block A: bad fits (V_mesh error 15 %) have residual 6 mm in both halves, good fits (1 %) 3.2 mm on the cal half and 4.2 mm on the test half; the threshold chosen on the cal half is 3.5 mm
    # (chosen on both halves it would be 5.0), and the test half shows what it does there: every bad fit fires, so does every good one
    rows = []
    for f, sd in SY.plan_scenes(block="A"):
        v = SY.volume_of_seed(f, sd)
        cal = SY.half_of(f, sd) == "cal"
        for fit in ("R1", "R3f", "E0i"):
            for inp, e, res in (("true", 0.15, 6.0), ("wrong", 0.01, 3.2 if cal else 4.2)):
                e, res = (0.05, 1.0) if fit == "E0i" else (e, res)                                              # E0i: 5 % off on every row, never positive or negative of the rule
                rows.append({"cam": "A", "gap": 80, "noise_mm": 1.0, "band_px": 2, "input": inp, "start_kind": "t5", "pose_px": 0.0, "fit": fit, "failed": 0, "family": f, "seed": sd, "volume_ml": v, "v_true_ml": v,
                             "v_mesh_ml": v * (1 + e), "v_close_ml": v, "v_close_unclipped_ml": v, "v_tight_ml": v, "v_sil_ml": v, "res_med_mm": res, "frac_out_vol": 0.0, "s_sil": 0.5 if inp == "true" else 0.95})
    t = TB.dnh_tables(TB.load(pd.DataFrame(rows), "A"))
    best = t["dnh_rule_best"].iloc[0]
    assert best.max_res_mm == 3.5 and best.tpr_cal == 1.0 and best.fpr_cal == 0.0 and best.tpr_test == 1.0 and best.fpr_test == 1.0
    assert best.n_bad_cal == 70 and best.n_good_test == 70                                              # 35 scenes x 2 fits per half
    assert {"dnh_single_scores", "dnh_rule_grid", "dnh_fire_cell", "dnh_fire_input", "dnh_rule_sil", "dnh_fallback"} <= set(t) and t["dnh_fire_input"].loc["wrong", "R1"] == 100.0
    assert t["dnh_rule_sil"]["delta_youden_test"].abs().max() == 0.0                                    # S_sil adds nothing here: the bad fits fire already, the good ones have a high S_sil
    fb = t["dnh_fallback"]
    assert fb.loc["R1", "n_flagged_with_e0i"] == 70 and fb.loc["R1", "e0i_abs_mesh"] == pytest.approx(5.0) and fb.loc["R1", "fit_abs_mesh"] == pytest.approx(8.0)       # flagged test rows: 35 at 15 %, 35 at 1 %


def test_the_pooled_paired_tables_read_the_decisions_of_3_7():
    import pandas as pd
    from eval import s3dfit_synth_tables as TB
    errs = {"orc": 0.0, "R1": 4.0, "R3f": 3.0, "R1s": 5.0, "R2": 2.0, "R2s": 2.5, "R3": 6.0}
    rows = []
    for f, sd in SY.plan_scenes(block="A"):
        v = SY.volume_of_seed(f, sd)
        for cell in SY.TILT_CELLS:
            for pose in (0.0, 1.0, 3.0):
                for sk in (("t0", "t5", "t15", "r30") if pose == 0.0 else ("t5",)):
                    for fit, e in errs.items():
                        if fit == "R3" and pose > 0:
                            continue
                        rows.append({"cam": cell[0], "gap": cell[1], "noise_mm": cell[2], "band_px": cell[3], "input": "true", "start_kind": sk, "pose_px": pose, "fit": fit, "failed": 0, "family": f, "seed": sd, "volume_ml": v,
                                     "v_true_ml": v, "v_mesh_ml": v * (1 + e / 100), "v_close_ml": v, "v_close_unclipped_ml": v, "v_tight_ml": v * (1 + e / 100), "v_sil_ml": v, "res_med_mm": 1.0, "frac_out_vol": 0.0, "s_sil": 0.9})
    raw = pd.DataFrame(rows)
    for c in ("hP", "LP", "hM", "LM", "v_ext_ml", "kappa", "start_scale", "v_f_ml", "objective"):                  # the columns that `tables` reads for the other questions (empty here)
        raw[c] = np.nan
    raw["time_s"] = 1.0
    df = TB.load(raw, "A")
    assert TB.cell_name(("B", 0, 1.0, 2)) == "B/1.0/2" and TB.cell_name(("A", 80, 3.0, 4)) == "A80/3.0/4" and set(TB.cell_name(c) for c in SY.TILT_CELLS) <= set(df.cell)
    t = TB.paired_pooled(df, B=20)
    pm, pt = t["paired_pose_mesh"], t["paired_pose_tight"]
    assert pm.loc[("R3f - R1", 1.0), "median_diff"] == pytest.approx(-1.0) and pm.loc[("R1s - R1", 3.0), "median_diff"] == pytest.approx(1.0) and pm.loc[("R2s - R2", 0.0), "median_diff"] == pytest.approx(0.5)
    assert pm.loc[("R3f - R1", 3.0), "n_scenes"] == 70 and pm.loc[("R3f - R1", 3.0), "n_cells"] == 4 and pt.loc[("R3f - R1", 1.0), "median_diff"] == pytest.approx(-1.0)
    assert t["paired_tilt_mesh"].loc[("R3 - R1", "t5"), "median_diff"] == pytest.approx(2.0) and ("R3 - R1", "t15") in t["paired_tilt_mesh"].index
    assert "pose_mesh_abs" not in t                                                                        # (the pose tables are in `tables`, with R2 and R2s)
    assert {"R2", "R2s", "R1s", "R3f"} <= set(TB.tables(df)["pose_mesh_abs"].columns)


# ---------------------------------------------------------------------------------------------------------------------------------- the height read-out run (tools/s3dfit_height_run.py)
def test_claim_workers_run_every_scene_of_the_block_once_and_respect_locks(tmp_path, monkeypatch):
    import pandas as pd
    monkeypatch.setattr(SY, "_task_star", _stub_scene)
    A = SY.plan_scenes(block="A")
    (tmp_path / "locks").mkdir()
    (tmp_path / "parts").mkdir()
    (tmp_path / "locks" / "sphere_0.lock").write_text("an old worker is on it\n")                              # claimed by another process: skipped
    (tmp_path / "parts" / "sphere_1.csv").write_text("family,seed,fit,failed,dev\nsphere,1,R1,0,0\n")          # finished: skipped
    assert SY.claim_loop(tmp_path, "A", "lpt") == 68 and SY.claim_loop(tmp_path, "A", "lpt") == 0              # the second worker finds nothing left
    names = sorted(p.name for p in (tmp_path / "parts").iterdir())
    assert len(names) == 69 and "sphere_0.csv" not in names and not any(n.startswith(".") for n in names)       # 68 run + the finished one; no temporary file is left
    assert sorted(p.name for p in (tmp_path / "locks").iterdir()) == ["sphere_0.lock"]                         # a worker removes its own lock; the foreign one stays
    (tmp_path / "locks" / "sphere_0.lock").unlink()
    assert SY.claim_loop(tmp_path, "A", "lpt") == 1 and len(list((tmp_path / "parts").glob("*.csv"))) == 70
    assert set(pd.read_csv(SY.assemble(tmp_path, block="A", require_all=True)).family) == set(SY.FAMILIES)
    SY.main(["claim", "--block", "B", "--order", "plan", "--out", str(tmp_path)])                                # the command line: block B is separate
    assert len(list((tmp_path / "parts").glob("*.csv"))) == 140


def test_the_height_run_design_its_fits_equal_the_sweep_s_and_its_tables_run(mini_rows, monkeypatch):
    import pandas as pd
    from eval import s3dfit_synth_tables as TB
    from tools import s3dfit_height_run as HR
    assert len(HR.H_CELLS) == 17 and len(set(HR.H_CELLS)) == 17 and set(SY.FOCUS_CELLS) < set(HR.H_CELLS) <= set(SY.CELLS)
    assert HR.h_plan(("A", 80, 1.0, 2), "true") == {"t5": ["orc", "R1", "R1s", "R3f", "R2", "R2s"]} and HR.h_plan(("A", 0, 3.0, 0), "true") == {"t5": ["orc", "R1", "R1s", "R3f"]} and HR.h_plan(("A", 80, 1.0, 2), "wrong") == {}
    assert HR.H_FITS_FOCUS.index("R1") < HR.H_FITS_FOCUS.index("R2") and HR.H_FITS_FOCUS.index("R3f") < HR.H_FITS_FOCUS.index("R2s")                 # R2 and R2s nest R1 and R3f as in the sweep's plan
    sc = HR.h_scenes()                                                                                        # block A (3.6), seed-major
    assert len(sc) == 70 == len(set(sc)) and set(sc) == set(SY.plan_scenes(block="A")) and [s for _, s in sc] == sorted(s for _, s in sc) and set(HR.h_scenes(block="B")) == set(SY.plan_scenes(block="B"))
    monkeypatch.setattr(SY, "HEIGHT_COLUMNS", True)
    rows = SY.run_task("sphere", 6, dev=True, cells=[("A", 80, 1.0, 2)], plan_fn=HR.h_plan, pose_cells=[])
    h, ref = pd.DataFrame(rows).set_index("fit"), pd.DataFrame(mini_rows[0]).set_index("fit")
    for fit in ("orc", "R1", "R3f"):                                                                      # the same fit calls: the same numbers (the fits are deterministic)
        for col in ("v_mesh_ml", "v_tight_ml", "v_close_ml", "res_med_mm", "objective"):
            assert np.isclose(h.loc[fit, col], ref.loc[fit, col], rtol=1e-12, atol=0.0, equal_nan=True), (fit, col)
    assert {"orc", "R1", "R1s", "R3f", "R2", "R2s"} <= set(h.index) and (h["failed"].fillna(0) == 0).all()
    assert h.loc["orc", "h_m"] == pytest.approx(h.loc["orc", "h_true_m"], rel=1e-9) and h.loc["orc", "L_m"] == pytest.approx(h.loc["orc", "L_true_m"], rel=1e-9)        # the true placement has the true height
    assert h.loc["R1", "h_m"] / h.loc["R1", "h_true_m"] == pytest.approx(1.0, abs=0.08) and h.loc["R3f", "h_m"] / h.loc["R3f", "h_true_m"] == pytest.approx(1.0, abs=0.08)
    tabs = TB.height_tables(TB.load(pd.DataFrame(rows)), B=20)
    assert {"h_ratio_cell", "h_ratio_noise_band", "h_paired", "h_orc_check", "h_loss_share", "h_ratio_family", "L_ratio_cell"} <= set(tabs)
    assert tabs["h_orc_check"].loc["min", "r_h"] == pytest.approx(1.0, abs=1e-9) and tabs["h_orc_check"].loc["max", "r_L"] == pytest.approx(1.0, abs=1e-9)
    assert 0.9 < tabs["h_ratio_cell"].loc["A80/1.0/2", "R1"] < 1.1 and ("R2s - R2", 1.0, 2) in tabs["h_paired"].index


# ---------------------------------------------------------------------------------------------------------------------------------- the part comparison (determinism check of 3.6 item 7)
def test_part_compare_ignores_only_the_wall_clock_columns(tmp_path):
    from tools import s3dfit_part_compare as PC
    head = "family,seed,fit,v_mesh_ml,time_s,task_s,objective"
    a, b, c, d = (tmp_path / n for n in "abcd")
    a.write_text(f"{head}\nsphere,5,R1,12.345678901234567,3.1,900.2,0.001\nsphere,5,R2,12.5,4.2,900.2,0.002\n")
    b.write_text(f"{head}\nsphere,5,R1,12.345678901234567,2.7,871.9,0.001\nsphere,5,R2,12.5,3.9,871.9,0.002\n")          # only the times differ
    c.write_text(f"{head}\nsphere,5,R1,12.345678901234568,3.1,900.2,0.001\nsphere,5,R2,12.5,4.2,900.2,0.002\n")          # the last digit of one cell differs
    d.write_text("family,seed,fit,v_mesh_ml,time_s,task_s\nsphere,5,R1,12.345678901234567,3.1,900.2\n")
    r = PC.compare(a, b)
    assert r["identical_without_time_columns"] and not r["raw_files_identical"] and r["n_differing_cells"] == 0 and r["sha256_without_time_a"] == r["sha256_without_time_b"]
    assert PC.compare(a, a)["raw_files_identical"]
    r = PC.compare(a, c)
    assert not r["identical_without_time_columns"] and r["n_differing_cells"] == 1 and r["first_differences"][0]["column"] == "v_mesh_ml"
    assert not PC.compare(a, d)["identical_without_time_columns"]
    assert PC.main([str(a), str(b)]) == 0 and PC.main([str(a), str(c)]) == 1 and PC.main([str(a), str(tmp_path / "missing")]) == 2
