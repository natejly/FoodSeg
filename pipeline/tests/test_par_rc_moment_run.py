"""Tests of the glue of eval.par_rc_moment_run (stage 3b2 of track PAR/recon: the per-cell run) on a MADE-UP scene: a 0.096 x 0.072 x 0.048 m box standing on the plane z = 0, four views of it in four tilted
frames, 2500 scan points on its upper surface, eight cameras at 45 degrees and 0.25 m, and stand-ins for MAIN's loaders and fusion (a Grid with a 4 mm pitch, a convex voxeliser, MAIN's `sdf` / `fuse_sdf` /
`sam_arms` arithmetic).  No mirror data, no MAIN code, no trimesh.

What is checked: the similarity fit; the pool placed from the mesh's own frame against a fresh draw on the placed mesh; the per-view statistics against the core's `view_stats` on the placed mesh (raw and
levelled, four pairs, the counts, the angle); the memoised hull; the cell record end to end (schema, blocks, fusion variants at rung B and NP, determinism of everything but `clock`); the NP duplicate; the
separation of the truth (a different truth changes `oracle_true` and nothing else; a truth file opened outside the oracle function stops the cell); the claim queue; the `_DONE` marker; canonical JSON.
"""
from __future__ import annotations

import json
import math
import os
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest
from scipy import ndimage as ndi
from scipy.spatial import Delaunay

from eval import par_rc_moment as M
from eval import par_rc_moment_io as IO
from eval import par_rc_moment_run as RUN

NS = 30000                      # samples of a pool in these tests (the run uses 200 000)
S0 = 1.2
L, W, H = 0.08, 0.06, 0.04      # the mesh in its own frame; placed it is S0 times larger
N_CAM = 8


# ------------------------------------------------------------------------------------------------------------------------------ made-up geometry
def rot(axis, deg):
    a = np.asarray(axis, float)
    a = a / np.linalg.norm(a)
    th = math.radians(deg)
    K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    return np.eye(3) + math.sin(th) * K + (1 - math.cos(th)) * K @ K


def box(l, w, h):
    x, y, z = l / 2, w / 2, h / 2
    V = np.array([[-x, -y, -z], [x, -y, -z], [x, y, -z], [-x, y, -z], [-x, -y, z], [x, -y, z], [x, y, z], [-x, y, z]])
    F = np.array([[0, 2, 1], [0, 3, 2], [4, 5, 6], [4, 6, 7], [0, 1, 5], [0, 5, 4], [1, 2, 6], [1, 6, 5], [2, 3, 7], [2, 7, 6], [3, 0, 4], [3, 4, 7]])
    return V, F


def c2w(centre, target):
    f = np.asarray(target, float) - centre
    f = f / np.linalg.norm(f)
    r = np.cross(f, [0, 0, 1.0])
    r = r / np.linalg.norm(r)
    T = np.eye(4)
    T[:3, 0], T[:3, 1], T[:3, 2], T[:3, 3] = r, np.cross(f, r), f, centre
    return T


def ring(k=N_CAM, elev=45.0, dist=0.25, target=(0.0, 0.0, 0.024)):
    out = []
    for i in range(k):
        az, el = 2 * math.pi * i / k, math.radians(elev)
        out.append(c2w(np.asarray(target) + dist * np.array([math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el)]), target))
    return np.stack(out)


class FuGrid:
    """MAIN's `Grid` (s3deasy_fusion) with a coarse pitch."""

    def __init__(self, item, margin=0.03, p=0.004):
        n = item.n
        u2 = np.cross(n, [1, 0, 0] if abs(n[0]) < .9 else [0, 1, 0])
        u2 = u2 / np.linalg.norm(u2)
        v2 = np.cross(n, u2)
        self.n, self.d, self.u2, self.v2, self.p = n, item.d, u2, v2, p
        uvh = self.to_uvh(item.P)
        lo, hi = uvh.min(0) - margin, uvh.max(0) + margin
        lo[2] = 0.0
        hi[2] = uvh[:, 2].max() + 0.02
        self.o = lo
        self.shape = tuple(np.ceil((hi - lo) / p).astype(int))
        ii = np.stack(np.meshgrid(*[np.arange(s) for s in self.shape], indexing="ij"), -1).reshape(-1, 3)
        self.uvh = lo + (ii + .5) * p
        self.item_xy = uvh[:, :2].mean(0)

    def to_uvh(self, X):
        return np.stack([X @ self.u2, X @ self.v2, X @ self.n + self.d], 1)

    def vol_ml(self, occ):
        return float(occ.sum()) * self.p ** 3 * 1e6


def voxelise_mesh(grid, V, F):
    """Stand-in for MAIN's: re-seated like MAIN's, filled by the convex hull of the vertices (the made-up meshes are convex)."""
    Y = grid.to_uvh(V)
    Y[:, :2] += grid.item_xy - Y[:, :2].mean(0)
    Y[:, 2] -= Y[:, 2].min()
    return (Delaunay(Y - grid.o).find_simplex(grid.uvh - grid.o) >= 0).reshape(grid.shape)


def sdf(occ):
    return ndi.distance_transform_edt(occ) - ndi.distance_transform_edt(~occ)


def fuse_sdf(occs):
    acc = None
    for o in occs:
        s = sdf(o)
        acc = s if acc is None else acc + s
    return acc / len(occs) > 0


def sam_arms(per, occs, grid, f_volume, min_meshes=3, min_fuse=3):
    ok = {k: v for k, v in per.items() if "extent_matched" in v}
    if len(ok) < min_meshes:
        return {a: {"volume_ml": None, "n": len(ok)} for a in ("S_raw", "S_ext", "S_fuse", "S_mid")}
    arms = {"S_raw": {"volume_ml": float(np.median([v["raw"] for v in ok.values()])), "n": len(ok)}, "S_ext": {"volume_ml": float(np.median([v["extent_matched"] for v in ok.values()])), "n": len(ok)}}
    arms["S_fuse"] = {"volume_ml": float(grid.vol_ml(fuse_sdf(occs))), "n": len(occs)} if len(occs) >= min_fuse else {"volume_ml": None, "n": len(occs)}
    arms["S_mid"] = {"volume_ml": None, "n": len(occs)}
    return arms


def build(root: Path, truth_z: float = 1.0, open_truth_in_load_cell: bool = False):
    """The made-up scene: returns a namespace with the fake loaders, `main`, the cells and the arrays."""
    mirror = root / "mirror"
    (mirror / "scan/gt").mkdir(parents=True, exist_ok=True)
    (mirror / "scan/gt.json").write_text("{}")
    Vb, Fb = box(L * S0, W * S0, H * S0)
    Vb = Vb + np.array([0, 0, H * S0 / 2])
    Pall, Nall = M.sample_surface(Vb, Fb, 20000, 1)
    P = Pall[(Pall[:, 2] > 0.002) & (Nall[:, 2] > -0.2)][:2500]
    Q = M.sample_surface(Vb, Fb, 20000, 2)[0]
    Q[:, 2] *= truth_z
    np.savez(mirror / "scan/gt/points.npz", xyz=Q, label=np.ones(len(Q), int))
    n, d = np.array([0.0, 0.0, 1.0]), 0.0
    K = np.array([[190.0, 0, 127.0], [0, 190.0, 95.0], [0, 0, 1.0]])
    cams = SimpleNamespace(index=np.arange(N_CAM), T_cw=ring(), K_depth=np.tile(K, (N_CAM, 1, 1)), size=(256, 192), normal=np.ones(N_CAM, bool), depth_dir=None)
    item = SimpleNamespace(n=n, d=d, P=P)
    Vl, Fl = box(L, W, H)
    vol_local = L * W * H
    sams, views = {}, []
    for i in range(4):
        Rp = rot([1, 0, 0], 25.0) @ rot([0, 0, 1], 15.0 * i)
        t = np.array([0.02 * i, -0.01, 0.07])
        sam = SimpleNamespace(local_vol=vol_local)
        sams[f"{i:06d}"] = sam
        em = (S0 * 1.0) ** 3 * vol_local * 1e6
        views.append(dict(id=f"{i:06d}", frame=i, sam=sam, verts=Vl.copy(), faces=Fl.copy(), placed=(S0 * (Vl @ Rp.T) + t, Fl.copy()),
                          row={"raw": vol_local * 1e6, "extent_matched": em, "ext_scale_rel": S0, "pose_scale": 1.0, "conv": "R"}, committed={"extent_matched": em}))

    def load_cell(main, cell, mir):
        if open_truth_in_load_cell:
            Path(mir, "scan/gt.json").read_text()
        return SimpleNamespace(cell=cell, iid=1, run_dir=mirror / "run", scan_dir=mirror / "scan", run={}, item=item, view_files=[mirror / f"views/gt__s998000__i1__f{i:06d}.npz" for i in range(4)],
                               sam_dir=mirror / "sam", cameras=cams, mirror=mir)

    def load_views(main, cd, shared=None, committed=None, placed=False, want_mesh_facts=False):
        return [SimpleNamespace(T_cw=np.eye(4), K_view=np.eye(3), path=None, error=None, mesh_facts=None, **v) for v in views]

    def oracle_true_samples(main, cell, mir):
        z = np.load(Path(mir) / "scan/gt/points.npz")
        return {"Q": z["xyz"][z["label"] == 1].astype(float), "gt_id": 1, "members": list(z.files), "cameras": cams, "plane_n": n, "plane_d_item": 0.0, "dz": 0.005}

    io = SimpleNamespace(load_cell=load_cell, load_views=load_views, oracle_true_samples=oracle_true_samples, read_fit_json=lambda mir, tag, scene: {"per_view": {v["id"]: v["committed"] for v in views}})
    main = SimpleNamespace(fu=SimpleNamespace(Grid=FuGrid, voxelise_mesh=voxelise_mesh, sdf=sdf, fuse_sdf=fuse_sdf), fit=SimpleNamespace(sam_arms=sam_arms))
    log = RUN.OpenLog(roots=(str(mirror),))
    log.install()
    env = SimpleNamespace(main=main, io=io, mirror=mirror, log=log, ident=None, out=root / "out", code={"blobs": {}, "dirty": [], "commit_files": None, "commit_head": None}, versions={}, cache_stats={"hits": 0, "misses": 0},
                          memo={"active": False}, unit_cells=[])

    def cell(tag, sensor="ip", rung="B"):
        return {"celltag": tag, "scene": "s998000", "sensor": sensor, "rung": rung, "masks": "gt", "scan_dir": "x", "capture": "T0", "split": "DEV"}

    u2, v2 = M.horizontal_basis(n)
    return SimpleNamespace(env=env, cell=cell, n=n, d=d, P=P, Q=Q, cams=cams, views=views, item=item, n_P=len(P), item_xy=np.array([(P @ u2).mean(), (P @ v2).mean()]), Vl=Vl, Fl=Fl)


@pytest.fixture(autouse=True)
def small_pools(monkeypatch):
    monkeypatch.setattr(M, "N_SAMPLES", NS)


def fresh_unit():
    return SimpleNamespace(shared={}, meshes={}, true={})


def view_of(sc, i=0):
    return SimpleNamespace(T_cw=np.eye(4), K_view=np.eye(3), path=None, error=None, mesh_facts=None, **sc.views[i])


# ------------------------------------------------------------------------------------------------------------------------------ geometry helpers
def test_place_reproduces_an_affine_placement_exactly_even_when_the_rotation_is_slightly_sheared():
    rng = np.random.default_rng(3)
    X = rng.normal(size=(500, 3)) * 0.05
    R = rot([1, 2, 3], 37.0)
    s, t = 1.37, np.array([0.1, -0.2, 0.3])
    B = s * R * (1.0 + 4e-8 * rng.normal(size=(3, 3)))                                          # MAIN's rotation comes from a float32 quaternion: a rotation only to about 4e-8
    Y = X @ B.T + t
    pl = RUN.Place(X, Y)
    assert pl.res < 1e-12 and np.allclose(pl.B, B, atol=1e-12) and np.allclose(pl.t, t, atol=1e-12) and np.allclose(pl.points(X), Y, atol=1e-12)
    assert pl.det > 0 and pl.s == pytest.approx(s, rel=1e-6) and np.allclose(pl.R @ pl.R.T, np.eye(3), atol=1e-12) and np.allclose(pl.R, R, atol=1e-6)
    n_l = np.array([0.3, -0.5, 0.8])
    n_l = n_l / np.linalg.norm(n_l)
    a = np.cross(n_l, [1.0, 0.0, 0.0])
    b = np.cross(n_l, a)                                                                        # two tangents of the local plane
    n_p = pl.normals(n_l[None, :])[0]
    assert np.linalg.norm(n_p) == pytest.approx(1.0) and abs((B @ a) @ n_p) < 1e-12 and abs((B @ b) @ n_p) < 1e-12 and n_p @ (B @ n_l) > 0
    assert pl.det * np.linalg.det(np.diag([1.0, 1.0, -1.0])) < 0 and RUN.Place(X, X @ (B * np.array([1.0, 1.0, -1.0])).T + t).det < 0      # a mirror image is a reflection
    assert RUN.Place(X, Y + rng.normal(size=Y.shape) * 1e-3).res > 1e-4                         # a noisy placement is not an affine image at 1e-9 m


def test_the_pool_placed_from_the_meshs_own_frame_equals_a_fresh_draw_on_the_placed_mesh(tmp_path):
    sc = build(tmp_path)
    v = view_of(sc, 2)
    mc = RUN.MeshCache(v)
    pl = RUN.Place(mc.V, v.placed[0])
    P1, N1 = pl.points(mc.P), pl.normals(mc.N)
    P2, N2 = M.sample_surface(v.placed[0], v.placed[1], NS, 0)
    same = np.abs(P1 - P2).max(1) < 1e-9
    assert same.mean() > 0.9999 and np.abs(N1 - N2)[same].max() < 1e-9                          # only ties of the area CDF may differ


def test_hull_memo_computes_the_hull_once_per_array_and_changes_nothing(tmp_path):
    sc = build(tmp_path)
    V, F = sc.Vl, sc.Fl
    down = np.array([0.0, 0.2, -1.0])
    ref = M.level(V, F, down)
    with RUN.hull_memo() as st:
        a = M.level(V, F, down)
        b = M.level(V, F, down, rule="nearest")
        c = M.level(V.copy(), F, down)                                                           # another object: a miss
    assert st["active"] and st["calls"] == 3 and st["hits"] == 1
    assert np.array_equal(a[0], ref[0]) and a[1] == ref[1] and a[2]["facet_area_frac"] == ref[2]["facet_area_frac"] and np.array_equal(c[0], ref[0])
    assert M._hull.__name__ == "_hull"                                                           # restored


# ------------------------------------------------------------------------------------------------------------------------------ the mesh side of one view
def test_view_block_equals_the_cores_view_stats_on_the_placed_mesh(tmp_path):
    sc = build(tmp_path)
    groups = RUN.camera_groups(sc.cams)
    assert len(groups) == 1 and groups[0][1][0, 2] == 127.5 and groups[0][1][1, 2] == 95.5          # K_depth + 0.5 (W4)
    cams = (groups[0][0], groups[0][1], groups[0][2])
    for i in (0, 3):
        v = view_of(sc, i)
        mc = RUN.MeshCache(v)
        with RUN.hull_memo():
            blk, internals = RUN.view_block(mc, v, sc.n, sc.d, sc.item_xy, sc.n_P, groups)
        vol = blk["vol_m3"]
        assert vol == pytest.approx(L * W * H * S0 ** 3, rel=1e-12)
        ref = M.view_stats(v.placed[0], v.placed[1], vol, sc.n, sc.d, sc.item_xy, cams=cams, n_P=sc.n_P, n_samples=NS)
        assert blk["largest"]["angle_deg"] == pytest.approx(ref["angle_deg"], abs=1e-9) and 20.0 < ref["angle_deg"] < 30.0
        for tag, key in (("raw", "raw"), ("largest", "lev")):
            for p in M.PAIRS:
                a, b = blk[tag]["stats"][p], ref[key][p]
                assert a["V_env"] == pytest.approx(b.V_env, rel=1e-9) and a["A"] == pytest.approx(b.A, rel=1e-9) and a["h99"] == pytest.approx(b.h99, rel=1e-9)
                assert (a["m"], a["n_pool"], a["n_vis"], a["n_draws"]) == (b.m, b.n_pool, b.n_vis, b.n_draws)
                assert a["rho"] == pytest.approx(b.rho, rel=1e-9)
        assert set(blk["raw"]["sens"]) == {"1.5", "3"} and set(blk["largest"]["sens"]) == {"1.5", "3"}
        for k in ("1.5", "3"):                                                                    # the sensitivity lines: pair a at 1.5 and 3 mm
            assert blk["raw"]["sens"][k]["V_env"] > 0 and blk["raw"]["sens"][k]["A"] != blk["raw"]["stats"]["a"]["A"]
        ref_n = M.view_stats(v.placed[0], v.placed[1], vol, sc.n, sc.d, sc.item_xy, cams=cams, n_P=sc.n_P, n_samples=NS, level_rule="nearest", pairs=("a",))
        assert blk["nearest"]["stats"]["a"]["V_env"] == pytest.approx(ref_n["lev"]["a"].V_env, rel=1e-9)
        assert set(blk["nearest"]["stats"]) == {"a"} and blk["nearest"]["sens"] == {}
        assert 0.2 < blk["raw"]["vis_share"] <= 1.0 and 0.2 < blk["largest"]["vis_share"] <= 1.0
        assert blk["largest"]["level"]["levelled"] and len(blk["largest"]["level"]["facet_normal_run"]) == 3
        assert "facet_normal" not in blk["largest"]["level"]
        assert blk["fit"]["residual_m"] < 1e-9 and internals["rel_vol"] < 1e-12


def test_view_block_stops_when_the_volume_does_not_match_the_committed_row(tmp_path):
    sc = build(tmp_path)
    groups = RUN.camera_groups(sc.cams)
    v = view_of(sc, 1)
    mc = RUN.MeshCache(v)
    v.row = dict(v.row, extent_matched=v.row["extent_matched"] * (1 + 1e-6))
    with pytest.raises(AssertionError, match="extent_matched"):
        RUN.view_block(mc, v, sc.n, sc.d, sc.item_xy, sc.n_P, groups)
    v2 = view_of(sc, 1)
    v2.committed = {"extent_matched": v2.row["extent_matched"] * (1 + 1e-6)}
    with pytest.raises(AssertionError, match="committed"):
        RUN.view_block(mc, v2, sc.n, sc.d, sc.item_xy, sc.n_P, groups)
    v3 = view_of(sc, 1)
    v3.placed = (v3.placed[0] + np.random.default_rng(0).normal(size=v3.placed[0].shape) * 1e-4, v3.placed[1])
    with pytest.raises(AssertionError, match="affine"):
        RUN.view_block(mc, v3, sc.n, sc.d, sc.item_xy, sc.n_P, groups)


def test_scan_block_uses_the_statistic_of_each_pair(tmp_path):
    sc = build(tmp_path)
    s = RUN.scan_block(sc.P, sc.n, sc.d)
    assert s["n_P"] == sc.n_P and set(s) == {"n_P", "bmax_2", "max_2", "mean_2", "bmax_1.5", "bmax_3"}
    for key, pair, c in (("bmax_2", "a", 0.002), ("bmax_2", "b", 0.002), ("max_2", "c", 0.002), ("mean_2", "d", 0.002), ("bmax_1.5", "a", 0.0015), ("bmax_3", "a", 0.003)):
        assert s[key] == dict(M.scan_envelope(sc.P, sc.n, sc.d, pair, c)._asdict())
    assert s["max_2"]["V_env"] != s["mean_2"]["V_env"] and s["bmax_1.5"]["A"] != s["bmax_3"]["A"]


# ------------------------------------------------------------------------------------------------------------------------------ a cell
def run_cell(sc, tag="EASY_T0_ip_B_gt_stock", rung="B", unit=None, sensor="ip"):
    c = sc.cell(tag, sensor, rung)
    sc.env.unit_cells = [c]
    return RUN.process_cell(sc.env, unit or fresh_unit(), c)


def without_clock(rec):
    return {k: v for k, v in rec.items() if k != "clock"}


def test_a_cell_record_has_every_block_and_the_fusion_variants_at_rung_b(tmp_path):
    sc = build(tmp_path)
    rec = run_cell(sc)
    assert rec["schema"] == RUN.SCHEMA and set(rec) == {"schema", "cell", "scan", "views", "oracle_true", "fusion", "identity", "receipts", "clock"}
    assert rec["cell"]["n_views_usable"] == 4 and rec["cell"]["view_ids"] == ["000000", "000001", "000002", "000003"] and rec["cell"]["n_P"] == sc.n_P
    assert set(rec["views"]) == set(rec["cell"]["view_ids"]) and all(set(b) >= {"raw", "largest", "nearest", "vol_m3"} for b in rec["views"].values())
    fu = rec["fusion"]
    assert fu["n_occ"] == 4 and fu["PF0"]["ml"] == pytest.approx(fu["PF0"]["count"] * fu["p_m"] ** 3 * 1e6, rel=1e-12) and fu["checks"]["mean_rule_core_equals_main"]
    for k in ("PF1", "PF_med", "PF_maj"):
        assert fu[k]["count"] > 0 and fu[k]["v1_ml"] > 0 and fu[k]["column"]["n_cols"] > 0
    assert fu["PF1"]["count"] == fu["PF0"]["count"]
    for pair in ("a", "b"):
        lv = fu["PF_lev"][pair]
        assert lv["n_views"] == 4 and lv["n_skipped"] == 0 and lv["v1_ml"] > 0 and lv["column"]["V_env_m3"] > 0 and all(0.5 < x < 2.0 for x in lv["s_xy"] + lv["s_z"])
    assert rec["identity"]["S_fuse_ml"] == fu["PF0"]["ml"] and rec["identity"]["S_raw_ml"] == pytest.approx(L * W * H * 1e6) and rec["identity"]["ok"] is None
    o = rec["oracle_true"]
    assert o["n_true_samples"] == 20000 and set(o["stats"]) == set("abcd") and set(o["sens"]) == {"1.5", "3"} and all("rho" not in s for s in o["stats"].values())
    assert all(s["V_env"] > 0 and s["m"] <= s["n_pool"] for s in o["stats"].values()) and 0.2 < o["vis_share"] <= 1.0
    r = rec["receipts"]
    assert r["leak"]["ok"] and r["leak"]["oracle_files"] == ["mirror:scan/gt/points.npz"] and r["leak"]["truth_outside_oracle"] == []
    fl = {f["path"]: f for f in r["files"]}
    assert fl["mirror:scan/gt/points.npz"]["oracle"] and not fl["mirror:scan/gt/points.npz"]["outside_oracle"] and fl["mirror:views/gt__s998000__i1__f000000.npz"]["opened"] is False
    assert r["checks"]["vol_vs_extent_matched_max_rel"] < 1e-12 and r["checks"]["place_residual_max_m"] < 1e-9 and r["same_as"] is None
    assert set(rec["clock"]["seconds"]) >= {"load", "scan", "views", "fusion", "oracle", "total"}
    json.loads(RUN.dumps(rec))                                                                   # serialisable, NaN and numpy scalars included


def test_rung_np_has_no_levelled_fusion_and_no_column_envelope(tmp_path):
    sc = build(tmp_path)
    rec = run_cell(sc, "EASY_T0_ip_NP_gt_stock", "NP")
    fu = rec["fusion"]
    assert "PF_lev" not in fu and all("column" not in fu[k] for k in ("PF1", "PF_med", "PF_maj")) and fu["PF1"]["v1_ml"] > 0


def test_two_runs_of_a_cell_are_identical_apart_from_the_clock(tmp_path):
    sc1, sc2 = build(tmp_path / "a"), build(tmp_path / "b")
    r1, r2 = run_cell(sc1), run_cell(sc2)
    assert RUN.dumps(without_clock(r1)) == RUN.dumps(without_clock(r2))
    assert r1["clock"]["seconds"]["total"] >= 0 and "started" in r1["clock"]


def test_the_second_np_cell_with_equal_inputs_is_a_copy_with_its_own_keys(tmp_path):
    sc = build(tmp_path)
    ca, cb = sc.cell("EASY_T0_ip_NP_gt_stock", "ip", "NP"), sc.cell("EASY_T0_v3b_NP_gt_stock", "v3b", "NP")
    sc.env.unit_cells = [ca, cb]
    unit = fresh_unit()
    ra = RUN.process_cell(sc.env, unit, ca)
    RUN.write_json(RUN.cell_path(sc.env.out, ca["celltag"], ca["scene"]), ra)
    rb = RUN.process_cell(sc.env, unit, cb)
    assert rb["receipts"]["same_as"] == ca["celltag"] and rb["cell"]["celltag"] == cb["celltag"] and rb["cell"]["sensor"] == "v3b"
    assert rb["receipts"]["fingerprint"] == ra["receipts"]["fingerprint"]
    for k in ("scan", "views", "fusion", "oracle_true"):
        assert RUN.dumps(rb[k]) == RUN.dumps(ra[k]), k
    assert "views" not in rb["clock"]["seconds"]                                                 # not recomputed
    sc2 = build(tmp_path / "other")                                                              # an NP cell whose inputs differ is computed in full
    sc2.item.P = sc2.item.P[:-7]
    sc2.env.unit_cells = [ca, cb]
    sc2.env.out = sc.env.out
    rc = RUN.process_cell(sc2.env, fresh_unit(), cb)
    assert rc["receipts"]["same_as"] is None and "views" in rc["clock"]["seconds"]


def test_a_different_truth_changes_the_oracle_block_and_nothing_else(tmp_path):
    ra = run_cell(build(tmp_path / "a", truth_z=1.0))
    rb = run_cell(build(tmp_path / "b", truth_z=1.4))
    assert ra["oracle_true"] != rb["oracle_true"] and ra["oracle_true"]["stats"]["a"]["V_env"] != rb["oracle_true"]["stats"]["a"]["V_env"]
    for k in ("cell", "scan", "views", "fusion", "identity"):
        assert RUN.dumps(ra[k]) == RUN.dumps(rb[k]), k
    assert ra["receipts"]["fingerprint"] == rb["receipts"]["fingerprint"]


def test_a_truth_file_opened_outside_the_oracle_function_stops_the_cell(tmp_path):
    sc = build(tmp_path, open_truth_in_load_cell=True)
    with pytest.raises(PermissionError, match="gt.json"):
        run_cell(sc)


def test_open_log_flags_the_oracle_context_and_counts_writes(tmp_path):
    log = RUN.OpenLog(roots=(str(tmp_path),))
    log.install()
    p = tmp_path / "gt"
    p.mkdir()
    k0 = len(log.events)
    (p / "points.npz").write_bytes(b"x")                                                          # a write
    (p / "points.npz").read_bytes()
    with log.oracle():
        (p / "points.npz").read_bytes()
    (tmp_path / "other.txt").write_text("y")
    files = {f["path"]: f for f in log.files(k0, [tmp_path / "never"], tmp_path)}
    e = files["mirror:gt/points.npz"]                                                            # paths below the given mirror root are written relative to it
    assert e["oracle"] and e["outside_oracle"] and e["write"] and e["opened"] and e["truth_path"]
    assert files["mirror:never"]["opened"] is False and files["mirror:never"]["bytes"] is None and not files["mirror:never"]["truth_path"]
    leak = log.leak(list(files.values()))
    assert not leak["ok"] and leak["truth_outside_oracle"] == ["mirror:gt/points.npz"]
    only_oracle = [f for f in files.values() if f["path"] != "mirror:other.txt" and f["opened"]]
    assert log.leak([dict(f, outside_oracle=False) for f in only_oracle])["ok"]                 # opened inside the oracle context only: no leak


# ------------------------------------------------------------------------------------------------------------------------------ queue, marker, files
def test_claims_are_exclusive_and_a_dead_claim_is_taken_over(tmp_path):
    assert RUN.claim(tmp_path, "s998000__gt") and not RUN.claim(tmp_path, "s998000__gt")
    dead = 4194000
    while RUN.pid_alive(dead):
        dead += 1
    (tmp_path / "_claims" / "s998001__gt").write_text(f"{dead} 0\n")
    assert RUN.claim(tmp_path, "s998001__gt") and (tmp_path / "_claims" / "s998001__gt").read_text().split()[0] == str(os.getpid())
    (tmp_path / "_claims" / "s998002__gt").write_text(f"{os.getpid()} 0\n")                       # a live process: not taken over
    assert not RUN.claim(tmp_path, "s998002__gt")
    assert not RUN.claim(tmp_path, "s998002__gt", reclaim_dead=False)


def test_the_done_marker_is_written_only_when_every_cell_has_its_file(tmp_path):
    exp = [("t1", "s1"), ("t2", "s1"), ("t1", "s2")]
    RUN.write_json(RUN.cell_path(tmp_path, "t1", "s1"), {"a": 1})
    RUN.write_json(RUN.cell_path(tmp_path, "t2", "s1"), {"a": 1})
    assert not RUN.write_done_if_complete(tmp_path, exp) and not (tmp_path / "_DONE").exists()
    RUN.write_json(RUN.cell_path(tmp_path, "t1", "s2"), {"a": 1})
    assert RUN.write_done_if_complete(tmp_path, exp) and (tmp_path / "_DONE").read_text() == "3 cells\n"
    assert not RUN.write_done_if_complete(tmp_path, [])


def test_canonical_json_is_order_independent_and_handles_numpy_and_nan(tmp_path):
    a = {"b": np.float64(1.5), "a": [np.int64(2), np.bool_(True)], "n": float("nan"), "p": np.arange(3)}
    b = {"p": [0, 1, 2], "n": float("nan"), "a": [2, True], "b": 1.5}
    assert RUN.dumps(a) == RUN.dumps(b) == '{"a": [2, true], "b": 1.5, "n": NaN, "p": [0, 1, 2]}'
    RUN.write_json(tmp_path / "x/y.json", a)
    assert (tmp_path / "x/y.json").read_text() == RUN.dumps(a) + "\n" and not list((tmp_path / "x").glob(".*"))
    with pytest.raises(TypeError):
        RUN.dumps({"x": object()})


def test_the_driver_never_names_a_true_volume_and_only_the_oracle_block_calls_the_truth_loader():
    src = Path(RUN.__file__).read_text()
    assert "true_vol" not in src and "item_rows" not in src
    code = src.split('"""', 2)[2]
    assert code.count("oracle_true_samples(") == 1 and code.count("oracle_block(") == 2             # its definition and its single call
    assert "gt.json" not in code.replace('TRUTH_PARTS = ("/gt.json", "/gt/")', "")
