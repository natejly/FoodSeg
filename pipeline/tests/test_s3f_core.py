"""Tests of eval.s3f_core (docs/S3D_FIT.md 0.13): the mirror root, the guards (a planted truth read aborts), the carve capture on the library's regular grid (units, frames, the grid's affine), F and V_sil with their
identities, Q6 (the silhouette renderer against the analytic outline of a sphere, the shift search, the boundary distance, the common offset), the true mesh and the perturbed starts of TRUE x FIT, the aggregates MED / SIL,
the placement decomposition, the local runner.  Synthetic inputs only (tests/s3deasy_synth.py): no DEV, TEST or sealed file."""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import s3deasy_synth as SY  # noqa: E402

from eval import s3deasy_fit as F  # noqa: E402
from eval import s3deasy_fusion as FU  # noqa: E402
from eval import s3dfit_ceil as C  # noqa: E402
from eval import s3dfit_data as D  # noqa: E402
from eval import s3f_core as K  # noqa: E402
from eval.splat_c_fit import survivor_cells  # noqa: E402


# ------------------------------------------------------------------------------------------------------------------------------ the root and the guards
def test_the_mirror_root_replaces_the_cluster_prefix_and_nothing_else(tmp_path, monkeypatch):
    monkeypatch.delenv("S3F_ROOT", raising=False)
    assert K.mirror_root() == Path(K.DEFAULT_ROOT) and K.mirror_root(tmp_path) == tmp_path
    monkeypatch.setenv("S3F_ROOT", str(tmp_path / "m"))
    assert K.mirror_root() == tmp_path / "m" and K.mirror_root(tmp_path) == tmp_path                       # the option beats the environment
    assert K.localise(K.S_CLUSTER + "/mf3d/gen/scans/s998000", tmp_path) == tmp_path / "mf3d/gen/scans/s998000"
    assert K.localise("/somewhere/else/x", tmp_path) == Path("/somewhere/else/x")
    tsv = tmp_path / "c.tsv"
    tsv.write_text(f"EASY_T0_ip_B_gt_stock\tEASY\t{K.S_CLUSTER}/mf3d/gen/scans/s998000\tT0\tip\tB\tgt\t-\tstock\t1\tDEV\n")
    c = K.read_cells(tsv, tmp_path)[0]
    assert c["scan_dir"] == str(tmp_path / "mf3d/gen/scans/s998000") and c["scene"] == "s998000"
    assert K.truth_dir(c, tmp_path) == tmp_path / "mf3d/gen/scans/s998000"
    c2 = dict(c, sensor="v3b", scan_dir=str(tmp_path / "mf3d/var/v3b_nom/stock/s998000"))
    assert K.truth_dir(c2, tmp_path) == tmp_path / "mf3d/gen/scans/s998000"                               # the truth is the ip scan's for both sensors at T0
    with pytest.raises(PermissionError):
        K.check_dev(dict(c, split="TEST"))
    with pytest.raises(PermissionError):
        K.check_dev(dict(c, scene="s996500"))


def test_a_planted_truth_read_aborts_on_every_fit_path_and_the_oracle_scope_is_narrow(tmp_path):
    sc = SY.make_scene(tmp_path)
    gt_json, pts, mask = sc["scan"] / "gt.json", sc["scan"] / "gt" / "points.npz", sc["scan"] / "gt" / "masks" / "000000.png"
    for masks in ("gt", "sam"):
        with K.scope(masks, "planted"):
            with pytest.raises(K.LeakError):
                gt_json.read_text()
            with pytest.raises(K.LeakError):
                np.load(pts)
    with K.scope("gt", "masks are an input of the GT arms"):
        mask.read_bytes()                                                                                   # allowed: the GT masks of the 'gt' source
    with K.scope("sam", "chain masks"):
        with pytest.raises(K.LeakError):
            mask.read_bytes()
    with K.scope("oracle", "truth"):
        np.load(pts)
        gt_json.read_text()
        with pytest.raises(K.LeakError):
            mask.read_bytes()                                                                               # the oracle scope opens the two truth files only
    # the second wall: a truth entry point called on the fit path raises, and the functions are restored
    orig = (D.true_shape, D.registration)
    with K.NoTruth():
        with pytest.raises(K.LeakError):
            D.true_shape(sc["scan"])
        with pytest.raises(K.LeakError):
            D.registration(sc["scan"], "B", np.zeros((3, 3)), np.array([0, 1.0, 0]), 0.0)
        from eval import s3deasy_oext as O
        with pytest.raises(K.LeakError):
            O.true_item(sc["scan"])
    assert (D.true_shape, D.registration) == orig and D.true_shape(sc["scan"]).volume_ml == pytest.approx(SY.V_SPHERE(SY.R_TRUE))


def test_a_planted_truth_read_is_stopped_by_each_entry_point_of_notruth_itself(monkeypatch):
    """`D.true_shape` calls `O.true_item` and `build_solid` inside, so a real call raises even if `true_shape` were missing from the list: the mutant that dropped it from TARGETS survived the first mutant run on the cluster.
    Here every target is first replaced by a harmless function, so that only NoTruth's own replacement of THAT name can raise, and it is restored exactly afterwards."""
    import importlib
    assert set(K.NoTruth.TARGETS) == {("eval.s3dfit_data", "true_shape"), ("eval.s3dfit_data", "registration"), ("eval.s3deasy_oext", "true_item"), ("eval.surfbias_truth", "build_solid")}
    fakes = {}
    for mod, name in K.NoTruth.TARGETS:
        fakes[(mod, name)] = (lambda *a, _n=name, **k: f"harmless {_n}")
        monkeypatch.setattr(importlib.import_module(mod), name, fakes[(mod, name)])
    with K.NoTruth():
        for mod, name in K.NoTruth.TARGETS:
            with pytest.raises(K.LeakError):
                getattr(importlib.import_module(mod), name)("anything")
    for mod, name in K.NoTruth.TARGETS:
        assert getattr(importlib.import_module(mod), name) is fakes[(mod, name)] and getattr(importlib.import_module(mod), name)("x") == f"harmless {name}"


# ------------------------------------------------------------------------------------------------------------------------------ C on the library's regular grid
@pytest.mark.parametrize("d", [0.0, 0.05])
def test_the_capture_grid_reproduces_the_survivors_with_the_right_units_and_frames(d):
    from eval import s3dfit_fit as FIT
    cap = dict(SY.toy_cap(), d=d)                                                                           # the capture plane at height 0 and at 5 cm (the sign of d matters only when it is not 0)
    Cg, M = K.capture_grid(cap)
    p = cap["vox"] / 2
    A = M[:3, :3]
    assert np.allclose(A.T @ A, np.eye(3) * p * p) and np.allclose(A / p, np.stack([cap["u"], cap["v"], cap["n"]], 1))        # isotropic, axes = the capture's (u, v, n), pitch vox / 2
    X, S = survivor_cells(cap)
    col, lay = np.nonzero(np.asarray(cap["cand"], bool))
    allidx = []
    for ox in (-p / 2, p / 2):
        for oy in (-p / 2, p / 2):
            for oz in (-p / 2, p / 2):
                pts = X[col, lay] + ox * cap["u"] + oy * cap["v"] + oz * cap["n"]
                idx = np.rint((pts - M[:3, 3]) @ np.linalg.inv(A).T).astype(int)
                assert np.allclose(idx @ A.T + M[:3, 3], pts, atol=1e-12)                                    # every sub-voxel centre sits on a node of the grid
                assert (Cg[idx[:, 0], idx[:, 1], idx[:, 2]] == S[col, lay]).all()                            # and carries the capture voxel's survivor flag
                allidx.append(idx)
    allidx = np.concatenate(allidx)
    surv = int(S.sum())
    assert len(np.unique(allidx, axis=0)) == len(allidx) == 8 * len(col)                                    # no two sub-voxels collide
    assert int(Cg[tuple(allidx.T)].sum()) == 8 * surv                                                       # survivors x 8 sub-voxels: the capture's volume
    assert (8 * surv) * p ** 3 == pytest.approx(surv * cap["vox"] ** 3, rel=1e-12)
    assert int(Cg.sum()) == 8 * surv + (Cg.size - len(allidx))                                              # everything that is not a candidate is True (unknown)
    P = np.array([[0.0, 0.05, 0.0]])
    scan = FIT.Scan(P, np.array([0.0, 1.0, 0.0]), 0.0, Cg, M)                                                # the library accepts it (isotropic, orthogonal)
    assert scan.vox == pytest.approx(p)
    carved = X[col, lay][~S[col, lay]]
    kept = X[col, lay][S[col, lay]]
    assert scan.seen_empty(carved[:50]).all() and not scan.seen_empty(kept[:50]).any()
    assert not scan.seen_empty(np.array([[1.0, 1.0, 1.0]])).any()                                            # outside the grid: unknown


def test_the_capture_with_a_floor_and_a_non_orthogonal_axis():
    cap = SY.toy_cap()
    bad = dict(cap, v=np.array([0.0, 0.1, 1.0]))
    with pytest.raises(ValueError):
        K.capture_grid(bad)


# ------------------------------------------------------------------------------------------------------------------------------ F, V_sil
@pytest.fixture(scope="module")
def scene(tmp_path_factory):
    root = tmp_path_factory.mktemp("core")
    sc = SY.make_scene(root)
    cell = D.load_cell(sc["stock"], sc["celltag"], sc["scene"], 1)
    return sc, cell


def test_f_is_the_body_of_hull_x_heightmap_and_its_affine_is_the_grids(scene):
    sc, cell = scene
    fg, diag = K.f_occupancy(cell.run1, cell.item, "sam", sc["scan"], 1)
    views, used = K.cell_views(cell.run1, "sam", sc["scan"], 1)
    grid = FU.Grid(cell.item)
    vol, _ = FU.hull_x_heightmap(grid, cell.item, views)
    assert fg.volume_ml() == pytest.approx(vol, rel=0, abs=1e-9) and diag["f_ml"] == pytest.approx(vol, abs=1e-9)         # identity (c1) on the synthetic cell
    assert 0.9 * SY.V_SPHERE(SY.R_TRUE) < vol < 1.12 * SY.V_SPHERE(SY.R_TRUE)
    rng = np.random.default_rng(0)
    idx = np.stack([rng.integers(0, s, 50) for s in grid.shape], 1)
    flat = np.ravel_multi_index(idx.T, grid.shape)
    assert np.allclose(idx @ fg.affine[:3, :3].T + fg.affine[:3, 3], grid.world[flat], atol=1e-9)                       # the affine maps the index to the world position of the voxel centre
    assert fg.empty().volume_ml() == 0.0 and fg.whole().volume_ml() == pytest.approx(np.prod(grid.shape) * grid.p ** 3 * 1e6)


def test_v_sil_identities_whole_grid_empty_and_half_space(scene):
    sc, cell = scene
    fg, _ = K.f_occupancy(cell.run1, cell.item, "sam", sc["scan"], 1)
    r = 0.03
    pitch = 0.001
    g = np.arange(-int(1.2 * r / pitch), int(1.2 * r / pitch) + 1)
    X = np.stack(np.meshgrid(g, g, g, indexing="ij"), -1).reshape(-1, 3) * pitch
    ball = (np.linalg.norm(X, axis=1) <= r).reshape(len(g), len(g), len(g)).astype(np.float32)
    n_item, d_item = cell.item.n, cell.item.d
    sol = C.Solid(ball, np.full(3, g[0] * pitch), pitch, np.eye(3), np.array([0.0, SY.R_TRUE, 0.0]), order=0)           # a ball of 3 cm radius inside the sphere's grid, above the plane
    v_ball = 4 / 3 * math.pi * r ** 3 * 1e6
    assert sol.volume_ml() == pytest.approx(v_ball, rel=0.01)
    assert K.v_sil(sol, fg.whole()) == pytest.approx(sol.mesh_ml(n_item, d_item), rel=0.01) and K.v_sil(sol, fg.whole()) == pytest.approx(v_ball, rel=0.01)       # F = the whole grid: V_mesh (1 %)
    assert K.v_sil(sol, fg.empty()) == 0.0                                                                     # F empty: 0
    c = fg.whole().centres()
    occ = np.zeros(fg.occ.shape, bool)
    occ.reshape(-1)[:] = c[:, 0] >= 0.0
    hs = K.FGrid(occ, fg.affine, fg.p)
    assert K.v_sil(sol, hs) == pytest.approx(0.5 * v_ball, rel=0.03)
    assert K.v_sil(C.AllSpace(), K.FGrid(fg.occ, fg.affine, fg.p)) == pytest.approx(fg.volume_ml())      # all of space intersected with F is F


# ------------------------------------------------------------------------------------------------------------------------------ Q6
def ball_surface_points(r=SY.R_TRUE, pitch=0.0007, centre=(0.0, SY.R_TRUE, 0.0)):
    g = np.arange(-int(1.1 * r / pitch), int(1.1 * r / pitch) + 1)
    X = np.stack(np.meshgrid(g, g, g, indexing="ij"), -1).reshape(-1, 3) * pitch
    occ = (np.linalg.norm(X, axis=1) <= r).reshape(len(g), len(g), len(g))
    return K.surface_voxel_points(occ, np.full(3, (g[0] - 0.5) * pitch), pitch) + np.asarray(centre), occ              # lo = the corner of voxel 0, so the points are the voxel centres


def test_the_silhouette_renderer_matches_the_analytic_outline_of_a_sphere():
    pts, _ = ball_surface_points()
    T = SY.ring_cameras(24)[3]
    d = float(np.linalg.norm(T[:3, 3] - np.array([0.0, SY.R_TRUE, 0.0])))
    rho = SY.K960[0, 0] * SY.R_TRUE / math.sqrt(d ** 2 - SY.R_TRUE ** 2)                                     # a sphere on the optical axis: a circle of radius f R / sqrt(d^2 - R^2)
    sil = K.render_silhouette(pts, T, SY.K960)
    area_radius = math.sqrt(sil.sum() / math.pi)
    assert abs(area_radius - rho) < 0.6                                                                    # px: the renderer's bias (stated, not tuned)
    ref = SY.silhouette(SY.fib_sphere(), T)                                                                # the synthetic scene's own mask of the same sphere
    assert abs(math.sqrt(ref.sum() / math.pi) - rho) < 0.8 and K.mean_boundary_distance(sil, ref) < 1.0


def test_the_silhouette_renderer_closes_the_gaps_between_sparse_surface_points():
    """The surface voxel centres of a coarse solid project 2 to 4 px apart; the closing with a 3 x 3 element and the filling of holes must still give the disk of the analytic outline.  Without the closing the same points fill
    43 % (pitch 1.5 mm) and 23 % (2 mm) of the disk (the mutant that dropped the closing survived the first mutant run on the cluster: the dense points of the test above need none)."""
    T = SY.ring_cameras(24)[3]
    d = float(np.linalg.norm(T[:3, 3] - np.array([0.0, SY.R_TRUE, 0.0])))
    disk = math.pi * (SY.K960[0, 0] * SY.R_TRUE / math.sqrt(d ** 2 - SY.R_TRUE ** 2)) ** 2
    for pitch in (0.0015, 0.002):
        pts, _ = ball_surface_points(pitch=pitch)
        assert 0.95 < K.render_silhouette(pts, T, SY.K960).sum() / disk < 1.05, pitch


def test_the_shift_search_recovers_integer_and_sub_pixel_shifts():
    yy, xx = np.mgrid[:720, :960]
    disc = lambda cx, cy, r: (xx - cx) ** 2 + (yy - cy) ** 2 <= r ** 2                                        # noqa: E731
    A = disc(480, 360, 70)
    B = disc(487, 356, 70)
    s = K.best_shift(A, B)
    assert (s["dx_int"], s["dy_int"]) == (7, -4) and s["iou1"] > 0.995 and s["iou0"] < s["iou1"] and not s["at_limit"]
    assert abs(s["dx"] - 7) < 0.3 and abs(s["dy"] + 4) < 0.3
    C2 = disc(482.5, 360, 70)
    s2 = K.best_shift(A, C2)
    assert abs(s2["dx"] - 2.5) < 0.4 and abs(s2["dy"]) < 0.3                                               # a half-pixel shift: the parabola's vertex
    assert K.best_shift(A, A)["dx_int"] == 0 and K.best_shift(A, A)["iou1"] == 1.0
    far = K.best_shift(A, disc(480 + 60, 360, 70))
    assert far["at_limit"]                                                                                  # beyond the window: flagged
    assert np.isnan(K.best_shift(A, np.zeros_like(A))["dx"])
    m = K.frame_measures(A, B)
    assert m["mag"] == pytest.approx(math.hypot(7, -4), abs=0.4) and m["bd1"] < m["bd0"] and not m["border"]
    assert K.shift_image(A, 7, -4)[360 - 4, 480 + 7] and K.shift_image(A, 7, -4).sum() == A.sum()


def test_boundary_distance_of_two_concentric_circles():
    yy, xx = np.mgrid[:720, :960]
    a = (xx - 480) ** 2 + (yy - 360) ** 2 <= 60 ** 2
    b = (xx - 480) ** 2 + (yy - 360) ** 2 <= 64 ** 2
    assert K.mean_boundary_distance(a, b) == pytest.approx(4.0, abs=0.35) and K.mean_boundary_distance(a, a) == 0.0
    from scipy.spatial.distance import cdist
    A = np.zeros((60, 90), bool)
    A[10:30, 10:40] = True
    B2 = np.zeros((60, 90), bool)
    B2[15:35, 20:50] = True
    B2[50:55, 80:88] = True                                                                                # an extra blob far away: the two one-sided distances differ
    pa, pb = np.argwhere(K.boundary(A)), np.argwhere(K.boundary(B2))
    D_ = cdist(pa, pb)
    assert K.mean_boundary_distance(A, B2) == pytest.approx(0.5 * (D_.min(1).mean() + D_.min(0).mean()), rel=1e-9) and abs(D_.min(1).mean() - D_.min(0).mean()) > 1.0
    assert not K.touches_border(a)
    for r, c in ((0, 5), (19, 5), (5, 0), (5, 19), (1, 5), (5, 18)):
        m = np.zeros((20, 20), bool)
        m[r, c] = True
        assert K.touches_border(m), (r, c)                                                                     # each side, 2 px deep
    m = np.zeros((20, 20), bool)
    m[2, 5] = m[17, 5] = m[5, 2] = m[5, 17] = True
    assert not K.touches_border(m)


def test_q6_on_the_synthetic_scene_exact_poses_and_a_known_offset():
    pts, _ = ball_surface_points()
    Ts = SY.ring_cameras(24)
    ref = [SY.silhouette(SY.fib_sphere(), T) for T in Ts]
    mags = [K.frame_measures(K.render_silhouette(pts, T, SY.K960), m)["mag"] for T, m in zip(Ts[::4], ref[::4])]
    assert max(mags) < 0.8                                                                                  # exact poses: the floor of the renderer and of the mask's convex-hull polygon
    tau = np.array([0.003, 0.0, 0.0])                                                                       # the shape is displaced 3 mm in the world: the silhouette moves f tau_perp / z
    shifts, cams = [], []
    for T, m in zip(Ts, ref):
        s = K.frame_measures(K.render_silhouette(pts + tau, T, SY.K960), m)
        shifts.append([s["dx"], s["dy"]])
        cams.append(T)
    expect = [np.hypot(*(SY.K960[0, 0] * (T[:3, :3].T @ -tau)[:2] / np.linalg.norm(T[:3, 3] - [0, SY.R_TRUE, 0]))) for T in Ts]       # the lateral part, to first order (the shift that undoes the displacement)
    got = [math.hypot(*s) for s in shifts]
    assert np.median(np.abs(np.array(got) - np.array(expect))) < 0.6
    est, res = K.common_translation(np.array(shifts), cams, [SY.K960] * 24, np.array([0.0, SY.R_TRUE, 0.0]))
    assert np.linalg.norm(est + tau) < 0.0008 and np.median(res) < 0.8                                         # Q6b: the common offset is recovered (it undoes the displacement) and little jitter remains
    j = np.array(shifts) + np.random.default_rng(1).normal(0, 2.0, (24, 2))
    est2, res2 = K.common_translation(j, cams, [SY.K960] * 24, np.array([0.0, SY.R_TRUE, 0.0]))
    assert 1.0 < np.median(res2) < 4.0


# ------------------------------------------------------------------------------------------------------------------------------ TRUE x FIT
def test_the_true_mesh_is_watertight_with_the_true_volume():
    r, pitch = 0.03, 0.0007
    g = np.arange(-int(1.3 * r / pitch), int(1.3 * r / pitch) + 1)
    X = np.stack(np.meshgrid(g, g, g, indexing="ij"), -1).reshape(-1, 3) * pitch
    occ = (np.linalg.norm(X, axis=1) <= r).reshape(len(g), len(g), len(g))
    lo = np.array([0.1, 0.2, -0.3]) + g[0] * pitch
    v_true = 4 / 3 * math.pi * r ** 3 * 1e6
    true = D.TrueShape("s998000", 1, v_true * 1.003, occ, lo, pitch, {}, np.zeros((1, 3)))
    V, Fc, info = K.true_mesh(true)
    import trimesh
    m = trimesh.Trimesh(V, Fc)
    assert info["watertight"] and m.is_watertight and m.volume * 1e6 == pytest.approx(true.volume_ml, rel=1e-6) and abs(info["rescale"] - 1) < 0.01
    assert np.allclose(m.center_mass, np.array([0.1, 0.2, -0.3]), atol=0.0008)                                  # the mesh sits where the solid sits (the true frame)


def test_the_perturbed_starts_follow_a2_item_6():
    ps = [K.draw_perturbation("s998003", k) for k in range(3)]
    assert all(0.8 <= p["scale"] <= 1.25 and 0.0 <= p["angle"] <= math.radians(30) and np.linalg.norm(p["shift"]) <= 0.02 and abs(np.linalg.norm(p["axis"]) - 1) < 1e-12 for p in ps)
    assert len({round(p["scale"], 6) for p in ps}) == 3                                                       # three different seeds
    again = K.draw_perturbation("s998003", 1)
    assert again["scale"] == ps[1]["scale"] and np.array_equal(again["shift"], ps[1]["shift"])                    # fixed draws
    assert K.draw_perturbation("s998004", 1)["scale"] != ps[1]["scale"]
    many = [K.draw_perturbation(f"s99800{i % 10}{i}", i) for i in range(400)]
    assert 0.8 <= min(p["scale"] for p in many) < 0.85 and 1.2 < max(p["scale"] for p in many) <= 1.25 and math.degrees(max(p["angle"] for p in many)) > 28 and math.degrees(max(p["angle"] for p in many)) <= 30 and 0.019 < max(np.linalg.norm(p["shift"]) for p in many) <= 0.02
    A, t, c = 0.9 * np.eye(3), np.array([0.1, 0.0, 0.2]), np.array([0.0, 0.05, 0.0])
    A2, t2 = K.perturb(A, t, c, ps[0])
    x = np.random.default_rng(2).normal(size=(5, 3))
    Q = __import__("scipy.spatial.transform", fromlist=["Rotation"]).Rotation.from_rotvec(ps[0]["axis"] * ps[0]["angle"]).as_matrix()
    want = c + ps[0]["scale"] * (Q @ ((x @ A.T + t) - c).T).T + ps[0]["shift"]
    assert np.allclose(x @ A2.T + t2, want, atol=1e-12)
    ident = {"scale": 1.0, "axis": np.array([0, 0, 1.0]), "angle": 0.0, "shift": np.zeros(3)}
    A3, t3 = K.perturb(A, t, c, ident)
    assert np.allclose(A3, A) and np.allclose(t3, t)


# ------------------------------------------------------------------------------------------------------------------------------ placements and aggregates
def test_scale_and_kappa_of_a_placement():
    R = __import__("scipy.spatial.transform", fromlist=["Rotation"]).Rotation.from_euler("xyz", [20, 35, -50], degrees=True).as_matrix()
    n = np.array([0.0, 1.0, 0.0])
    s, k = 1.3, 1.17
    A = (np.eye(3) + (k - 1) * np.outer(n, n)) @ (s * R)
    sh, kk = K.scale_kappa(A, n)
    assert sh == pytest.approx(s) and kk == pytest.approx(k)
    assert K.scale_kappa(0.8 * R, n) == pytest.approx((0.8, 1.0))                                              # a similarity: kappa 1


def test_the_aggregates_med_sil_and_the_read_out_views():
    ids = [f"{i:06d}" for i in (4, 2, 0, 6, 8, 10, 12, 14, 16, 18, 20, 22)]
    vals = np.arange(12.0)
    ss = np.array([0.5, 0.9, 0.7, 0.9, 0.3, 0.6, 0.8, 0.2, 0.4, 0.1, 0.95, 0.85])
    assert K.aggregate_med(vals) == 5.5
    top6 = np.argsort(-ss, kind="stable")[:6]                                                                  # 10, 1/3 (tie 0.9: the lower frame id first: ids 2 then 6), 11, 6, 2
    assert set(top6) == {10, 1, 3, 11, 6, 2}
    assert K.aggregate_sil(vals, ss, ids) == float(np.median(vals[sorted(top6)]))
    # odd counts: k = ceil(n / 2); ties go to the lower frame id
    assert K.aggregate_sil([1.0, 2.0, 3.0, 4.0, 5.0], [0.5, 0.9, 0.9, 0.1, 0.2], ["000010", "000004", "000002", "000000", "000008"]) == 2.0           # k = 3: {000002, 000004, 000010} -> values {3, 2, 1}: median 2
    assert K.aggregate_sil([1.0, 2.0, 3.0, 4.0], [0.9, 0.9, 0.9, 0.9], ["000003", "000001", "000002", "000000"]) == 3.0                                # k = 2, all tied: the two lowest frame ids {000000, 000001} -> values {4, 2}: 3
    assert K.aggregate_sil([5.0, 1.0, 2.0], [0.2, 0.9, 0.8], ["000001", "000002", "000003"]) == 1.5                                                  # n = 3: k = 2 -> values {1, 2}
    v, f = K.best_view(vals, ss, ids, highest=True)
    assert (v, f) == (10.0, "000020")
    v, f = K.best_view([3.0, 4.0, 5.0], [2.0, 1.0, 1.0], ["000007", "000005", "000003"], highest=False)
    assert (v, f) == (5.0, "000003")                                                                           # the lowest key, ties to the lower frame id
    assert math.isnan(K.aggregate_sil([], [], [])) and math.isnan(K.aggregate_med([]))


# ------------------------------------------------------------------------------------------------------------------------------ the local runner
def test_the_runner_resumes_logs_one_line_per_unit_and_counts_failures(tmp_path):
    log = tmp_path / "log.txt"
    units = [("a", "a"), ("b", "boom"), ("c", "c")]
    done, failed = K.run_units(units, K._selftest_unit, 1, log)
    assert (done, failed) == (2, 1)
    lines = log.read_text().splitlines()
    msgs = [ln.split(" ", 2)[2] for ln in lines]
    assert sum(1 for m in msgs if m.startswith("done ")) == 2 and sum(1 for m in msgs if m.startswith("FAIL ")) == 1 and msgs[0].startswith("START 3 units")
    done, failed = K.run_units(units[:1] + units[2:], K._selftest_unit, 2, log, nice=5)                          # two worker processes under nice
    assert (done, failed) == (2, 0) and log.read_text().splitlines()[-1].split(" ", 2)[2].startswith("END done 2 failed 0")
    with pytest.raises(K.LeakError):
        K.run_units([("x", "leak")], K._selftest_unit, 1, log)


def test_write_json_is_atomic_and_converts_numpy(tmp_path):
    p = tmp_path / "d" / "x.json"
    K.write_json(p, {"a": np.float32(1.5), "b": np.arange(3), "c": Path("/x")})
    assert json.loads(p.read_text()) == {"a": 1.5, "b": [0, 1, 2], "c": "/x"} and not list(p.parent.glob(".*tmp"))
