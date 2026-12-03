"""Checks of eval.posefix_harness on a tiny synthetic scan (numpy / PIL only): variant format read by foodscan.loader.Scan, rotation scaling, depth / pose metrics, registry, scoring on stored runs."""
import json
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

from eval import posefix_harness as H
from eval import posefix_poseerr as PE
from pipeline.synth.lidar import PoseNoiseParams

PARAMS = PoseNoiseParams(trans_step_m=0.001, rot_step_deg=0.3, jump_p=0.1, jump_m=(0.006, 0.010))
A = np.eye(4)
A[:3, :3] = np.array([[0, -1, 0], [0, 0, 1], [-1, 0, 0]], float)
A[:3, 3] = [0.1, -0.2, 0.3]
HW = (12, 16)


def _orbit(n):
    out = []
    for k in range(n):
        th = 2 * np.pi * k / n
        c = np.array([0.3 * np.cos(th), 0.3, 0.3 * np.sin(th)])
        z = -c / np.linalg.norm(c)
        x = np.cross([0, 1, 0], z); x /= np.linalg.norm(x)
        T = np.eye(4); T[:3, :3] = np.stack([x, np.cross(z, x), z], 1); T[:3, 3] = c
        out.append(A @ T)
    return np.array(out)


@pytest.fixture()
def scan(tmp_path):
    n = 10
    d = tmp_path / "s900001"
    for sub in ("rgb", "depth", "conf", "smooth_depth", "gt/depth_clean"):
        (d / sub).mkdir(parents=True)
    g = {"scene_id": "s900001", "provenance": {"seed": 7}, "world_to_arkit": A.tolist(),
         "pose_noise": {"enabled": True, "trans_step_m": PARAMS.trans_step_m, "rot_step_deg": PARAMS.rot_step_deg, "momentum": PARAMS.momentum, "jump_p": PARAMS.jump_p, "jump_m": list(PARAMS.jump_m)}}
    (d / "gt.json").write_text(json.dumps(g))
    (d / "meta.json").write_text(json.dumps({"formatVersion": 1, "device": "synthetic"}))
    G = _orbit(n)
    comp, _ = PE.scene_drift(d, n)
    E = PE.exported_from_drift(G, comp, A)
    rng = np.random.default_rng(0)
    rows = []
    for i in range(n):
        clean = rng.uniform(0.3, 0.5, HW).astype(np.float32)
        noisy = clean + rng.normal(0, 0.002, HW).astype(np.float32) + 0.001
        i_ = f"{i:06d}"
        clean.tofile(d / "gt/depth_clean" / f"{i_}.f32")
        noisy.tofile(d / "depth" / f"{i_}.f32")
        noisy.tofile(d / "smooth_depth" / f"{i_}.f32")
        np.full(HW, 2, np.uint8).tofile(d / "conf" / f"{i_}.u8")
        Image.fromarray(np.zeros((8, 8, 3), np.uint8)).save(d / "rgb" / f"{i_}.jpg")
        rows.append({"index": i, "timestamp": float(i), "trackingState": "normal", "intrinsics": [[20, 0, 8], [0, 20, 6], [0, 0, 1]], "transform": E[i].tolist(),
                     "imageWidth": 16, "imageHeight": 12, "depthWidth": HW[1], "depthHeight": HW[0]})
    (d / "frames.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    return d, G, E


def test_gt_recovered_from_exported(scan):
    d, G, E = scan
    sc = H.scene_poses(d)
    assert np.abs(sc["G"] - G).max() < 1e-9 and np.abs(sc["E"] - E).max() < 1e-12


def test_variant_loads_through_scan_with_poses_and_depth(scan, tmp_path):
    from foodscan.loader import Scan
    d, G, E = scan
    alt = tmp_path / "altdepth"
    alt.mkdir()
    for i in range(len(G)):
        np.full(HW, 0.4, np.float32).tofile(alt / f"{i:06d}.f32")
    v = H.make_variant(d, tmp_path / "v" / "s900001", poses=G, depth_dir=alt)
    s = Scan(v, poses="refined", depth="depth")
    assert s.pose_source == "refined" and len(s.frames) == len(G)
    cv = np.diag([1.0, -1.0, -1.0, 1.0])
    for f, T in zip(s.frames, G):
        assert np.abs(f.T_cw - T @ cv).max() < 1e-12
    assert np.all(s.frames[0].depth() == 0.4) and np.all(s.frames[0].depth(smoothed=True) == 0.4)
    assert s.frames[0].confidence() is not None and (s.frames[0].confidence() == 2).all()      # conf falls back to the scan's
    # poses are synced into frames.jsonl by default (the instance linker reads them from there), not with sync_frames=False
    assert np.abs(Scan(v, poses="arkit").frames[2].T_cw - G[2] @ cv).max() < 1e-12
    vn = H.make_variant(d, tmp_path / "vn" / "s900001", poses=G, sync_frames=False)
    assert np.abs(Scan(vn, poses="arkit").frames[2].T_cw - E[2] @ cv).max() < 1e-12 and np.abs(Scan(vn, poses="refined").frames[2].T_cw - G[2] @ cv).max() < 1e-12
    # untouched parts are symlinks, small files are copies; the original scan is not modified
    assert (v / "rgb").is_symlink() and (v / "gt").is_symlink() and not (v / "frames.jsonl").is_symlink()
    assert H.source_of(v) == d
    assert not (d / "poses_refined.json").exists() and np.array_equal(np.fromfile(d / "depth/000000.f32", "<f4"), np.fromfile(d / "depth/000000.f32", "<f4"))
    # no poses, no depth override: arkit Scan reads the exported poses
    v2 = H.make_variant(d, tmp_path / "v2" / "s900001")
    assert not (v2 / "poses_refined.json").exists()
    s2 = Scan(v2, poses="arkit")
    assert np.abs(s2.frames[3].T_cw - E[3] @ cv).max() < 1e-12
    assert np.abs(H.variant_input_poses(v) - G).max() < 1e-12 and np.abs(H.variant_input_poses(v2) - E).max() < 1e-12


def test_depth_dir_with_subdirs(scan, tmp_path):
    d, G, E = scan
    alt = tmp_path / "alt"
    (alt / "depth").mkdir(parents=True)
    for i in range(len(G)):
        np.full(HW, 0.42, np.float32).tofile(alt / "depth" / f"{i:06d}.f32")
    v = H.make_variant(d, tmp_path / "v3" / "s900001", depth_dir=alt)
    m = H.depth_metrics(v, which=("depth", "smooth_depth"))
    clean0 = np.fromfile(d / "gt/depth_clean/000000.f32", "<f4")
    assert abs(m["depth"]["med_abs_mm_by_frame"][0] - np.median(np.abs(0.42 - clean0)) * 1e3) < 1e-3
    assert m["smooth_depth"]["med_abs_mm"] != m["depth"]["med_abs_mm"]               # smooth_depth was left as the scan's


def test_depth_metrics_values(scan):
    d, G, E = scan
    m = H.depth_metrics(d)["depth"]
    clean = np.stack([np.fromfile(d / "gt/depth_clean" / f"{i:06d}.f32", "<f4") for i in range(len(G))])
    noisy = np.stack([np.fromfile(d / "depth" / f"{i:06d}.f32", "<f4") for i in range(len(G))])
    assert np.allclose(m["bias_mm_by_frame"], np.median((noisy - clean) * 1e3, axis=1), atol=1e-3)
    assert 0.5 < m["bias_mm"] < 1.5                                                   # the +1 mm bias injected
    assert m["valid_frac"] == 1.0


def test_pose_metrics_zero_for_gt_nonzero_for_exported(scan):
    d, G, E = scan
    z = H.pose_metrics(G, G)
    assert z["rigid_t_med"] < 1e-9 and z["rigid_r_med"] < 1e-6
    e = H.pose_metrics(E, G)
    assert e["rigid_t_med"] > 0.5 and e["rigid_r_med"] > 0.05


def test_rot_scale_identity_and_halving(scan):
    d, G, E = scan
    assert np.abs(H.rot_scaled_exported(d, 1.0) - E).max() < 1e-10
    Eh = H.rot_scaled_exported(d, 0.5)
    e1, eh = PE.aligned_error(E, G, "rotonly"), PE.aligned_error(Eh, G, "rotonly")
    assert np.median(eh["r_deg"]) < 0.75 * np.median(e1["r_deg"])
    assert np.abs(H.rot_scaled_exported(d, 0.0) - H.scene_poses(d)["G"]).max() > 1e-4         # translation drift stays
    # the scaled scan keeps the SOURCE scan for GT
    v = H.make_rot_scaled_scan(d, d.parent / "half" / "s900001", 0.5)
    assert H.source_of(v) == d
    assert np.abs(H.scene_poses(v)["G"] - G).max() < 1e-9
    assert np.abs(H.variant_input_poses(v) - Eh).max() < 1e-12
    z = H.rot_scaled_exported(d, 0.0)
    assert np.abs(z[:, :3, :3] - G[:, :3, :3]).max() < 1e-9           # no rotation drift -> GT rotations


def test_registry_and_builtin_arms(scan, tmp_path):
    assert {"ident", "oracle_pose", "shipped_poses", "shipped_poses_sync"} <= set(H.ARMS)
    d, G, E = scan
    o = H.ARMS["oracle_pose"](d, tmp_path / "w1" / "s900001", {})
    assert o.pose_refine is False and np.abs(H.variant_input_poses(o.variant_dir) - G).max() < 1e-12
    i = H.ARMS["ident"](d, tmp_path / "w2" / "s900001", {})
    assert i.pose_refine is True and np.abs(H.variant_input_poses(i.variant_dir) - E).max() < 1e-12
    with pytest.raises(ValueError):
        H.register("ident")(lambda *a: None)
    H.register("zz_test")(H.ARMS["ident"])
    assert "zz_test" in H.ARMS
    del H.ARMS["zz_test"]


def test_shipped_refined_poses_accepts_or_falls_back(scan, tmp_path):
    d, G, E = scan
    ref = tmp_path / "refit"
    ref.mkdir()
    P = G.copy()
    np.savez(ref / "s900001.npz", refined=P, idx=np.arange(len(G)), info=np.array(json.dumps({"mode": "refine"})))
    assert np.abs(H.shipped_refined_poses(d, ref) - G).max() < 1e-12
    np.savez(ref / "s900001.npz", refined=P, idx=np.arange(len(G)), info=np.array(json.dumps({"mode": "refused"})))
    assert np.abs(H.shipped_refined_poses(d, ref) - E).max() < 1e-12              # refused scenes keep the exported poses
    half = H.make_rot_scaled_scan(d, tmp_path / "h" / "s900001", 0.5)
    with pytest.raises(ValueError):
        H.shipped_refined_poses(half, ref)


STORED = Path("/tmp/volseg")


@pytest.mark.skipif(not (STORED / "out/sam/B/segbench/s901000.json").exists(), reason="stored volseg runs not pulled")
def test_score_on_stored_runs():
    gtinfo = json.loads((STORED / "gtinfo.json").read_text())
    scenes = [(s, Path(p).name) for s, p in (ln.split("\t") for ln in (STORED / "c1.txt").read_text().splitlines() if ln.strip())]
    res = H.score({"Bcopy": str(STORED / "out/sam") + ":B:raw", "P": str(STORED / "out/sam") + ":P:raw"}, scenes, gtinfo, STORED / "out", boot=200)
    a = res["arms"]
    assert res["n_scenes"] == 25 and a["B"]["item"][3] == 79
    assert abs(a["B"]["item"][0] - 15.0) < 0.1 and abs(a["NP"]["item"][0] - 7.4) < 0.1
    assert a["Bcopy"]["d_item_vs_B"][0] == 0.0 and abs(a["Bcopy"]["gap_closed_item"][0]) < 1e-12
    assert abs(a["NP"]["d_item_vs_B"][0] + 7.6) < 0.2
    assert "gap_closed_item" in a["P"] and 0 < a["P"]["gap_closed_item"][0] < 1
    assert "per-item strict" in H.render_md(res)
