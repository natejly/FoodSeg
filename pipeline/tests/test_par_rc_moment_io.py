"""Tests of eval.par_rc_moment_io (stage 3b1 of track PAR/recon: the data loaders and the identity gate): the path mapping, the cells file, the frames file and the cameras, the whitelist of MAIN's committed rows, the
mesh facts, the projection check, the cache counting and the verdict of note A3.2, all on tiny made-up files and arrays.  No mirror data, no MAIN code (`load_main` is only refused here)."""
from __future__ import annotations

import inspect
import json
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from eval import par_rc_moment_io as IO

S = IO.CLUSTER_S


def cells_text() -> str:
    rows = [("EASY_T0_ip_B_gt_stock", "ip", "B", "gt", "-", "DEV", "s998000"), ("EASY_T0_ip_P_gt_stock", "ip", "P", "gt", "-", "DEV", "s998000"), ("EASY_T0_ip_NP_gt_stock", "ip", "NP", "gt", "-", "DEV", "s998000"),
            ("EASY_T0_ip_B_sam_stock", "ip", "B", "sam", f"{S}/voldial/sam_dump/T0", "DEV", "s998000"), ("EASY_T0_v3b_NP_sam_stock", "v3b", "NP", "sam", f"{S}/voldial/sam_dump/T0", "DEV", "s998001"),
            ("EASY_T0_v3b_B_gt_stock", "v3b", "B", "gt", "-", "DEV", "s998001")]
    return "# comment\n" + "\n".join("\t".join([t, "EASY", f"{S}/mf3d/gen/scans/{sc}", "T0", sen, rung, mk, src, "stock", "1", sp]) for t, sen, rung, mk, src, sp, sc in rows) + "\n\n"


# ------------------------------------------------------------------------------------------------------------------------------ paths and cells
def test_map_path_maps_the_cluster_prefix_to_the_mirror(tmp_path):
    root = tmp_path / "mirror"
    assert IO.map_path(f"{S}/mf3d/gen/scans/s998000", root) == root / "mf3d/gen/scans/s998000"
    assert IO.map_path(S, root) == root
    assert IO.map_path(str(root / "s3deasy/views"), root) == root / "s3deasy/views"
    with pytest.raises(ValueError):
        IO.map_path("/somewhere/else/scans/s998000", root)
    with pytest.raises(ValueError):
        IO.map_path(S + "x/scans", root)                                   # a longer name that merely starts with the prefix


@pytest.mark.parametrize("bad", ["/s3deasy/test/stock/captures", "/voldial/sam_dump_tst/T0", "/s3dfit/ceil", "/mf3d/T6/scans/s998000"])
def test_map_path_refuses_test_and_unused_trees(tmp_path, bad):
    with pytest.raises(PermissionError):
        IO.map_path(S + bad, tmp_path / "mirror")
    with pytest.raises(PermissionError):
        IO.guard_path(str(tmp_path / "mirror_test_sealed" / "x"))


def test_read_cells_and_select_cells(tmp_path):
    p = tmp_path / "cells.tsv"
    p.write_text(cells_text())
    cells = IO.read_cells(p)
    assert len(cells) == 6
    c0 = cells[0]
    assert (c0["celltag"], c0["scene"], c0["sensor"], c0["rung"], c0["masks"], c0["capture"], c0["split"]) == ("EASY_T0_ip_B_gt_stock", "s998000", "ip", "B", "gt", "T0", "DEV")
    assert c0["scan_dir"] == f"{S}/mf3d/gen/scans/s998000"
    sel = IO.select_cells(cells)
    assert [c["celltag"] for c in sel] == ["EASY_T0_ip_B_gt_stock", "EASY_T0_ip_NP_gt_stock", "EASY_T0_ip_B_sam_stock", "EASY_T0_v3b_B_gt_stock"]     # no rung P, no NP with the chain's masks
    for c in sel:
        IO.check_cell(c)


def test_check_cell_refuses_test_sealed_and_unused_cells():
    ok = {"celltag": "t", "scene": "s998000", "split": "DEV", "capture": "T0", "masks": "gt", "scan_dir": f"{S}/mf3d/gen/scans/s998000"}
    IO.check_cell(ok)
    for key, val, exc in (("split", "TEST", PermissionError), ("scene", "s996500", PermissionError), ("scene", "s997999", PermissionError), ("capture", "T6", ValueError), ("masks", "samdir", ValueError),
                          ("scan_dir", f"{S}/s3dfit/stock/x", PermissionError)):
        with pytest.raises(exc):
            IO.check_cell({**ok, key: val})
    IO.check_cell({**ok, "scene": "s995999"})                                   # just outside the sealed block
    IO.check_cell({**ok, "scene": "s998000"})


def test_view_files_ids_and_frame_index(tmp_path):
    for name in ("gt__s998000__i1__f000002.npz", "gt__s998000__i1__f000000.npz", "gt__s998000__i1__f000010.npz", "sam__s998000__i1__f000001.npz", "gt__s998001__i1__f000000.npz", "gt__s998000__i2__f000003.npz"):
        (tmp_path / name).write_bytes(b"")
    assert IO.view_item_ids(tmp_path, "gt", "s998000") == [1, 2]
    assert IO.view_item_ids(tmp_path, "sam", "s998000") == [1]
    vf = IO.view_files(tmp_path, "gt", "s998000", 1)
    assert [p.name for p in vf] == ["gt__s998000__i1__f000000.npz", "gt__s998000__i1__f000002.npz", "gt__s998000__i1__f000010.npz"]
    assert [IO.frame_index_of(p) for p in vf] == [0, 2, 10]
    assert IO.view_item_ids(tmp_path, "sam", "s998099") == []


# ------------------------------------------------------------------------------------------------------------------------------ frames and cameras
def frame_line(i: int, dw=256, dh=192) -> str:
    T = np.eye(4)
    T[:3, 3] = [0.1 * i, 0.0, 0.5]
    return json.dumps({"index": i, "timestamp": float(i), "trackingState": "normal", "intrinsics": [[1440.0, 0.0, 960.0], [0.0, 1440.0, 720.0], [0.0, 0.0, 1.0]], "transform": T.tolist(), "imageWidth": 1920,
                       "imageHeight": 1440, "depthWidth": dw, "depthHeight": dh})


def test_parse_frames_forms_the_depth_intrinsics_as_main_does():
    fr = IO.parse_frames(frame_line(0) + "\n\n" + frame_line(3) + "\n")
    assert sorted(fr) == [0, 3]
    f = fr[3]
    assert f["size"] == (256, 192) and f["rgb_size"] == (1920, 1440) and f["tracking"] == "normal"
    Kd = f["K_depth"]
    assert (Kd[0, 0], Kd[1, 1]) == pytest.approx((192.0, 192.0))                 # 1440 x 256 / 1920
    assert (Kd[0, 2], Kd[1, 2]) == pytest.approx((127.5, 95.5))                  # 960 x 256 / 1920 - 0.5 and 720 x 192 / 1440 - 0.5
    assert Kd[2, 2] == 1.0 and Kd[0, 1] == 0.0
    assert f["K_rgb"][0, 0] == 1440.0                                            # the colour intrinsics are kept as they are
    T = f["T_scan"]
    assert T[:3, 3] == pytest.approx([0.3, 0.0, 0.5])
    assert np.diag(T)[:3] == pytest.approx([1.0, -1.0, -1.0])                    # ARKit -> OpenCV axes: camera-to-world


def test_load_cameras_reads_the_runs_poses_and_the_scans_intrinsics(tmp_path):
    run, scan = tmp_path / "run1", tmp_path / "scan"
    run.mkdir()
    scan.mkdir()
    (scan / "frames.jsonl").write_text("\n".join(frame_line(i) for i in range(4)) + "\n")
    Ts = np.stack([np.eye(4), np.eye(4) * np.array([1, 1, 1, 1.0])])
    Ts[1, :3, 3] = [0.0, 0.2, 0.0]
    np.savez(run / "poses.npz", index=np.array([0, 2]), T_cw=Ts, normal=np.array([True, False]))
    cam = IO.load_cameras(run, scan)
    assert cam.index.tolist() == [0, 2] and cam.T_cw.shape == (2, 4, 4) and cam.K_depth.shape == (2, 3, 3)
    assert cam.size == (256, 192) and cam.normal.tolist() == [True, False] and cam.depth_dir == scan / "depth"
    assert cam.T_cw[1, 1, 3] == 0.2                                              # the run's pose, not the scan's
    np.savez(run / "poses.npz", index=np.array([0, 9]), T_cw=Ts)
    with pytest.raises(KeyError):
        IO.load_cameras(run, scan)
    (scan / "frames.jsonl").write_text(frame_line(0) + "\n" + frame_line(2, dw=128, dh=96) + "\n")
    np.savez(run / "poses.npz", index=np.array([0, 2]), T_cw=Ts)
    with pytest.raises(ValueError):
        IO.load_cameras(run, scan)


def test_read_depth_masks_low_confidence_far_and_non_finite(tmp_path):
    d = np.array([[0.3, 0.9, np.nan, 0.5], [0.4, 0.4, 0.4, 0.4], [0.2, 0.2, 0.2, 0.2]], "<f4")
    c = np.array([[2, 2, 2, 1], [2, 2, 2, 2], [0, 1, 2, 2]], np.uint8)
    (tmp_path / "depth").mkdir()
    (tmp_path / "conf").mkdir()
    d.tofile(tmp_path / "depth" / "000007.f32")
    c.tofile(tmp_path / "conf" / "000007.u8")
    out = IO.read_depth(tmp_path / "depth", tmp_path / "conf", 7, (4, 3))
    assert out.shape == (3, 4)
    assert out[0].tolist() == pytest.approx([0.3, 0.0, 0.0, 0.0])                # far, NaN, low confidence
    assert out[2].tolist() == pytest.approx([0.0, 0.0, 0.2, 0.2])
    assert out[1].tolist() == pytest.approx([0.4] * 4)


# ------------------------------------------------------------------------------------------------------------------------------ committed rows (whitelist)
def test_read_committed_keeps_only_whitelisted_columns_and_arms(tmp_path):
    p = tmp_path / "rows.csv"
    head = "scene,gt_id,item_id,category,object,sensor,masks,rung,arm,kind,volume_ml,true_vol_ml,n_meshes,n_views,frames_used,fallback,note,flagged,gt_convexity,v_stock,v_carve,v_plane,v_env,hidden_ml,celltag"
    lines = [head,
             's998000,1,1,apple,"red, big",ip,gt,B,S_ext,S,231.5088747,999.5,12,12,0;2,,"a, b",,0.9,1,2,3,4,5,EASY_T0_ip_B_gt_stock',
             "s998000,1,1,apple,x,ip,gt,B,S_raw,ref,246.6322828,999.5,12,12,0;2,,,,0.9,1,2,3,4,5,EASY_T0_ip_B_gt_stock",
             "s998000,1,1,apple,x,ip,gt,B,S_fuse,S,248.214375,999.5,11,12,0;2,,,,0.9,1,2,3,4,5,EASY_T0_ip_B_gt_stock",
             "s998000,1,1,apple,x,ip,gt,B,f,S,266.7,999.5,24,24,0;2,,,,0.9,1,2,3,4,5,EASY_T0_ip_B_gt_stock"]
    p.write_text("\n".join(lines) + "\n")
    out = IO.read_committed(p)
    assert sorted(a for (_, _, a) in out) == ["S_ext", "S_fuse", "S_raw"]
    r = out[("EASY_T0_ip_B_gt_stock", "s998000", "S_ext")]
    assert r["volume_ml"] == 231.5088747 and r["n_meshes"] == 12 and r["sensor"] == "ip" and r["masks"] == "gt" and r["rung"] == "B" and r["item_id"] == 1
    assert out[("EASY_T0_ip_B_gt_stock", "s998000", "S_fuse")]["n_meshes"] == 11
    assert "999.5" not in str(out) and "true_vol" not in str(out)                           # the truth column never enters
    p.write_text("\n".join(lines + [lines[1]]) + "\n")
    with pytest.raises(ValueError):
        IO.read_committed(p)
    p.write_text("scene,arm,volume_ml\ns,S_ext,1.0\n")
    with pytest.raises(ValueError):
        IO.read_committed(p)                                                      # a file without the key columns is refused


def test_read_fit_json_keeps_only_per_view_whitelist(tmp_path):
    d = tmp_path / "s3deasy/fits/TAG"
    d.mkdir(parents=True)
    pv = {"000000": {"raw": 1.0, "extent_matched": 0.9, "aligned": 1.0, "pose_scale": 0.08, "ext_scale_rel": 0.95, "conv": "Rt", "placed_ml": 2.0, "hid": {"x_ml": 3}, "mesh_h_cm": 8.0}, "000002": {"error": "no mesh"}}
    (d / "s998000.json").write_text(json.dumps({"iid": 1, "arms": {"S_raw": {"volume_ml": 1.5, "n": 12}, "S_ext": {"volume_ml": 1.4, "n": 12}, "S_fuse": {"volume_ml": None, "n": 0}, "S_hid": {"v_carve_ml": 5}}, "per_view": pv,
                                                "frames_picked": [0, 2], "n_views": 2, "n_meshes": 1, "leak": {"files": ["x"]}}))
    r = IO.read_fit_json(tmp_path, "TAG", "s998000")
    assert r["arms"]["S_raw"] == {"volume_ml": 1.5, "n": 12} and r["arms"]["S_fuse"]["volume_ml"] is None and sorted(r["arms"]) == ["S_ext", "S_fuse", "S_raw"]
    assert sorted(r["per_view"]["000000"]) == ["conv", "ext_scale_rel", "extent_matched", "placed_ml", "pose_scale", "raw"]
    assert r["per_view"]["000002"] == {"error": "no mesh"} and r["frames_picked"] == [0, 2] and "leak" not in r
    assert IO.read_fit_json(tmp_path, "TAG", "s999999") is None


# ------------------------------------------------------------------------------------------------------------------------------ mesh and point facts
def cube():
    V = np.array([[x, y, z] for x in (0, 1) for y in (0, 1) for z in (0, 1)], float)
    F = np.array([[0, 2, 3], [0, 3, 1], [4, 5, 7], [4, 7, 6], [0, 1, 5], [0, 5, 4], [2, 6, 7], [2, 7, 3], [0, 4, 6], [0, 6, 2], [1, 3, 7], [1, 7, 5]])
    return V, F


def test_mesh_facts_closed_outward_flipped_and_open():
    V, F = cube()
    f = IO.mesh_facts(V, F)
    assert f["closed"] and f["n_verts"] == 8 and f["n_faces"] == 12 and f["n_open_edges"] == 0 and f["n_nonmanifold_edges"] == 0
    assert abs(f["signed_volume_m3"]) == pytest.approx(1.0)
    flipped = IO.mesh_facts(V, F[:, ::-1])
    assert flipped["closed"] and flipped["signed_volume_m3"] == pytest.approx(-f["signed_volume_m3"]) and flipped["outward"] != f["outward"]
    assert f["outward"] or flipped["outward"]
    o = IO.mesh_facts(V, F[:-1])
    assert not o["closed"] and o["n_open_edges"] == 3
    dup = IO.mesh_facts(V, np.vstack([F, F[:1]]))
    assert not dup["closed"] and dup["n_repeated_directed"] == 3 and dup["n_nonmanifold_edges"] == 3


def test_nn_spacing_on_lattices():
    g = np.stack(np.meshgrid(np.arange(8), np.arange(8), np.arange(3), indexing="ij"), -1).reshape(-1, 3) * 0.002
    s = IO.nn_spacing(g)
    assert s["nn_mm"]["p50"] == pytest.approx(2.0) and s["share_single_voxel"] == 1.0 and s["share_nn_below_0p75mm"] == 0.0 and s["n"] == len(g)
    dense = IO.nn_spacing(g * 0.25)
    assert dense["nn_mm"]["p50"] == pytest.approx(0.5) and dense["share_single_voxel"] < 1.0 and dense["share_nn_below_0p75mm"] == 1.0


def test_project_check_tells_camera_to_world_from_world_to_camera():
    a = np.radians(40.0)
    R = np.array([[np.cos(a), 0.0, np.sin(a)], [0.0, 1.0, 0.0], [-np.sin(a), 0.0, np.cos(a)]])
    T = np.eye(4)
    T[:3, :3], T[:3, 3] = R, [0.3, 0.1, 0.2]
    K = np.array([[100.0, 0.0, 4.5], [0.0, 100.0, 3.5], [0.0, 0.0, 1.0]])
    c = np.array([[0.0, 0.0, 0.5], [0.01, 0.005, 0.5], [-0.01, -0.01, 0.5], [0.0, 0.0, 0.502]])
    P = c @ R.T + T[:3, 3]                                                        # camera-to-world as MAIN's Frame.sam_to_world
    depth = np.full((8, 10), 0.5)
    ok = IO.project_check(P, T, K, depth, "c2w")
    assert ok["inside"] == 1.0 and ok["with_depth"] == 1.0 and ok["n_agree"] == 4 and ok["agree"] == 1.0 and ok["median_dz_mm"] == pytest.approx(0.0, abs=1.5)
    bad = IO.project_check(P, T, K, depth, "w2c")
    assert bad["agree"] < 0.5 and bad["n_agree"] < 4
    far = IO.project_check(P, T, K, depth * 0 + 0.6, "c2w")
    assert far["agree"] == 0.0 and far["with_depth"] == 1.0                      # inside the image, depth 10 cm off


def test_stride_order_is_a_permutation_that_spreads():
    sc = [f"s{998000 + i}" for i in range(23)]
    out = IO.stride_order(sc, 5)
    assert sorted(out) == sorted(sc) and out[:5] == ["s998000", "s998005", "s998010", "s998015", "s998020"] and out[5] == "s998001"


# ------------------------------------------------------------------------------------------------------------------------------ cache counting, the truth rule, MAIN's tree
def fake_main(calls):
    def factory(cache_dir, orig):
        def lv(V, F):
            key = IO.mesh_key(V, F)
            p = Path(cache_dir) / f"{key}.json"
            calls.append((str(cache_dir), key))
            if p.exists():
                return float(json.loads(p.read_text())["vol_m3"]), "hit", None
            p.write_text(json.dumps({"vol_m3": float(np.sum(V))}))
            return float(np.sum(V)), "computed", None
        return lv
    sc = SimpleNamespace(local_volume=lambda V, F: (-1.0, "orig", None))
    return SimpleNamespace(sc=sc, fit=SimpleNamespace(_cached_local_volume=factory))


def test_mesh_volume_cache_counts_hits_and_misses_and_never_writes_the_mirror(tmp_path):
    mirror, miss = tmp_path / "meshvol", tmp_path / "miss"
    mirror.mkdir()
    V1, F1 = cube()
    V2 = V1 * 2.0
    (mirror / f"{IO.mesh_key(V1, F1)}.json").write_text(json.dumps({"vol_m3": 123.0}))
    calls: list = []
    m = fake_main(calls)
    orig = m.sc.local_volume
    stats: dict = {}
    before = sorted(p.name for p in mirror.iterdir())
    with IO.mesh_volume_cache(m, mirror, miss, stats):
        assert m.sc.local_volume is not orig
        v1 = m.sc.local_volume(V1, F1)
        v2 = m.sc.local_volume(V2, F1)
        v2b = m.sc.local_volume(V2, F1)                                           # the second call of a missed mesh reads the scratch copy
    assert m.sc.local_volume is orig
    assert v1[0] == 123.0 and v1[1] == "hit" and v2[1] == "computed"
    assert stats["hits"] == 1 and stats["misses"] == 2 and stats["miss_keys"] == [IO.mesh_key(V2, F1)] * 2      # a mesh that is not in the mirror counts as a miss every time it is asked for
    assert sorted(p.name for p in mirror.iterdir()) == before                     # nothing written to the mirror
    assert (miss / f"{IO.mesh_key(V2, F1)}.json").exists() and v2b[0] == v2[0]
    assert calls[0][0] == str(mirror) and calls[1][0] == str(miss)


def test_mesh_key_is_md5_of_float64_vertices_and_int64_faces():
    import hashlib
    V, F = cube()
    assert IO.mesh_key(V.astype(np.float32), F.astype(np.int32)) == hashlib.md5(V.astype(np.float32).astype(np.float64).tobytes() + F.astype(np.int64).tobytes()).hexdigest()


def test_only_oracle_functions_open_the_truth_files_and_no_function_names_the_true_volume():
    fns = [f for _, f in inspect.getmembers(IO, inspect.isfunction) if f.__module__ == IO.__name__]
    assert len(fns) > 20
    users = [f.__name__ for f in fns if "points.npz" in inspect.getsource(f) or "gt.json" in inspect.getsource(f)]
    assert users == ["oracle_true_samples"], users
    assert all(n.startswith("oracle_") for n in users)
    assert [f.__name__ for f in fns if "true_vol" in inspect.getsource(f)] == []
    assert [f.__name__ for f in fns if f.__name__.startswith("oracle_")] == ["oracle_true_samples"]


def test_load_main_refuses_a_directory_that_is_not_mains_tree(tmp_path):
    with pytest.raises(FileNotFoundError):
        IO.load_main(tmp_path)


def test_meminfo_is_positive():
    assert IO.meminfo_available_gb() > 0


# ------------------------------------------------------------------------------------------------------------------------------ comparison and the verdict of note A3.2
def make_world(tmp_path, shift_ext=0.0, shift_raw=0.0, conv_flip=False, fuse_shift=0.0, misses=0):
    """One cell, three views: the committed per-view rows in a made-up mirror, the local records, the committed rows."""
    tag, scene = "EASY_T0_ip_B_gt_stock", "s998000"
    d = tmp_path / "s3deasy/fits" / tag
    d.mkdir(parents=True, exist_ok=True)
    pv = {f"{i:06d}": {"raw": 100.0 + i, "extent_matched": 80.0 + i, "ext_scale_rel": 0.9 + 0.01 * i, "conv": "R", "placed_ml": 90.0 + i} for i in range(3)}
    (d / f"{scene}.json").write_text(json.dumps({"iid": 1, "arms": {"S_raw": {"volume_ml": 101.0, "n": 3}, "S_ext": {"volume_ml": 81.0, "n": 3}, "S_fuse": {"volume_ml": 91.0, "n": 3}}, "per_view": pv}))
    loc = {vid: {"raw": r["raw"] + shift_raw, "extent_matched": r["extent_matched"] * (1 + shift_ext), "ext_scale_rel": r["ext_scale_rel"] * (1 + shift_ext), "conv": ("Rt" if conv_flip else "R"),
                 "placed_ml": r["placed_ml"] + fuse_shift} for vid, r in pv.items()}
    rec = {"celltag": tag, "scene": scene, "sensor": "ip", "rung": "B", "masks": "gt", "iid": 1, "n_P": 5000, "fuse": True, "per_view": loc, "cache": {"hits": 3 - misses, "misses": misses},
           "arms": {"S_raw": {"volume_ml": 101.0 + shift_raw, "n": 3}, "S_ext": {"volume_ml": 81.0 * (1 + shift_ext), "n": 3}, "S_fuse": {"volume_ml": 91.0 + fuse_shift, "n": 3}},
           "seconds": {"load_cell": 1.0, "load_views": 2.0, "fuse_s": 3.0, "arms_s": 4.0, "total": 7.0}}
    com = {(tag, scene, "S_raw"): {"volume_ml": 101.0, "n_meshes": 3}, (tag, scene, "S_ext"): {"volume_ml": 81.0, "n_meshes": 3}, (tag, scene, "S_fuse"): {"volume_ml": 91.0, "n_meshes": 3}}
    return {(tag, scene): rec}, com


def run_verdict(tmp_path, **kw):
    recs, com = make_world(tmp_path, **kw)
    rows, pviews = IO.compare(recs, com, tmp_path)
    cache = {"hits": sum(r["cache"]["hits"] for r in recs.values()), "misses": sum(r["cache"]["misses"] for r in recs.values())}
    return IO.verdict(rows, pviews, cache)[0], rows, pviews


def test_verdict_passed_as_declared_when_every_arm_is_within_1e_6(tmp_path):
    v, rows, pviews = run_verdict(tmp_path)
    assert v == "passed as declared" and len(rows) == 1 and all(not p["missing"] for p in pviews)
    assert rows[0]["S_ext_diff"] == 0.0 and rows[0]["S_fuse_rel"] == 0.0 and rows[0]["n_main"] == 3 and rows[0]["n_local"] == 3


def test_verdict_one_voxel_of_fusion_is_a_failure_of_case_1_but_within_case_2(tmp_path):
    v, rows, _ = run_verdict(tmp_path, fuse_shift=0.003375)                         # one voxel of 1.5 mm: S_fuse off by 0.003375 mL, S_raw and S_ext exact
    assert v == "case 2 pending (d)" and rows[0]["S_fuse_rel"] == pytest.approx(0.003375 / 91.0)
    assert abs(rows[0]["S_fuse_diff"]) > IO.TOL_ML


def test_verdict_case_2_needs_every_check(tmp_path):
    assert run_verdict(tmp_path, shift_ext=0.0015)[0] == "case 2 pending (d)"      # 0.15 % in S_ext: inside the 0.2 % median and the 1 % maximum
    assert run_verdict(tmp_path, shift_ext=0.004)[0] == "failed"                   # the median above 0.2 %
    assert run_verdict(tmp_path, shift_ext=0.05)[0] == "failed"                    # above 1 %
    assert run_verdict(tmp_path, shift_raw=1e-3)[0] == "failed"                    # S_raw (and raw per view) off: the copy or the call is wrong
    assert run_verdict(tmp_path, conv_flip=True, shift_ext=0.0005)[0] == "failed"  # the per-view choice differs
    assert run_verdict(tmp_path, shift_ext=0.0005, misses=1)[0] == "failed"        # a mesh not found in the cache


def test_compare_per_view_rows_and_tables(tmp_path):
    recs, com = make_world(tmp_path, shift_ext=1e-3, fuse_shift=0.5)
    rows, pviews = IO.compare(recs, com, tmp_path)
    p = pviews[0]
    assert p["conv_equal"] and p["raw_abs_ml"] == 0.0 and p["ext_rel"] == pytest.approx(1e-3) and p["placed_abs_ml"] == pytest.approx(0.5)
    txt = IO.write_tables(rows, pviews, {"hits": 3, "misses": 0}, tmp_path / "o.csv", tmp_path / "o.md", "title", [recs[next(iter(recs))]["seconds"]])
    assert "Verdict (note A3.2)" in txt and "| S_ext |" in txt and "`ext_scale_rel` within 1e-12 relative: 0 of 3" in txt and "hits 3, misses 0" in txt
    lines = (tmp_path / "o.csv").read_text().splitlines()
    assert lines[0].startswith("celltag,scene,sensor,rung,masks,iid,n_P,n_local,n_main,S_raw_local,S_raw_main,S_raw_diff,S_raw_rel") and len(lines) == 2
    assert "true" not in lines[0]                                                  # no truth column
    missing_view = {k: dict(v) for k, v in recs.items()}
    missing_view[next(iter(recs))]["per_view"]["000009"] = {"raw": 1.0, "extent_matched": 1.0, "ext_scale_rel": 1.0, "conv": "R"}
    _, pv2 = IO.compare(missing_view, com, tmp_path)
    assert sum(p["missing"] for p in pv2) == 1


def test_load_records_prefers_the_record_with_fusion(tmp_path):
    for sub, fuse in (("a", False), ("b", True)):
        p = tmp_path / sub / "cells/T/s998000.json"
        p.parent.mkdir(parents=True)
        p.write_text(json.dumps({"celltag": "T", "scene": "s998000", "fuse": fuse, "tag": sub}))
    assert IO.load_records([tmp_path / "a", tmp_path / "b"])[("T", "s998000")]["tag"] == "b"
    assert IO.load_records([tmp_path / "b", tmp_path / "a"])[("T", "s998000")]["tag"] == "b"
