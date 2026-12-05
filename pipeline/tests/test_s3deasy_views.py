"""The frame rule and the view files of eval.s3deasy_views (docs/S3D_EASY.md 0.9.3, 0.9.4) on a SYNTHETIC scan directory (24 cameras on a ring, tiny images, masks, depth, confidence)."""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from eval import s3deasy_views as V  # noqa: E402

ARKIT_TO_CV = np.diag([1.0, -1.0, -1.0, 1.0])


def lookat_arkit(pos, target=(0.0, 0.0, 0.0)) -> np.ndarray:
    """ARKit camera-to-world (camera looks along -z, y up) of a camera at `pos` looking at `target`."""
    pos, target = np.asarray(pos, float), np.asarray(target, float)
    fwd = (target - pos) / np.linalg.norm(target - pos)
    z = -fwd
    x = np.cross([0.0, 1.0, 0.0], z)
    x /= np.linalg.norm(x)
    y = np.cross(z, x)
    T = np.eye(4)
    T[:3, 0], T[:3, 1], T[:3, 2], T[:3, 3] = x, y, z, pos
    return T


def make_scan(root: Path, n=24, elevs=None, side_px=40, border_frames=(), empty_frames=(), label=1) -> Path:
    """A scan directory the loader and the view builder read: n frames on a ring of radius 0.5 m, 192 x 256 depth, 1920-wide metadata, GT masks of a square of side_px pixels (at 96 x 72 resolution, upsampled by the
    builder) around the image centre, label `label`; frames in border_frames get a mask touching the border, frames in empty_frames none."""
    sd = root / "scan"
    for sub in ("rgb", "depth", "conf", "gt/masks"):
        (sd / sub).mkdir(parents=True, exist_ok=True)
    elevs = elevs if elevs is not None else [55.0 + (i % 6) for i in range(n)]
    rows = []
    for i in range(n):
        e, az = np.radians(elevs[i]), 2 * np.pi * i / n
        pos = 0.5 * np.array([np.cos(e) * np.cos(az), np.sin(e), np.cos(e) * np.sin(az)])
        rows.append({"index": i, "timestamp": float(i), "trackingState": "normal", "intrinsics": [[1440.0, 0, 960.0], [0, 1440.0, 720.0], [0, 0, 1.0]], "transform": lookat_arkit(pos).tolist(),
                     "imageWidth": 1920, "imageHeight": 1440, "depthWidth": 256, "depthHeight": 192})
        Image.fromarray(np.full((144, 192, 3), 100 + i, np.uint8)).save(sd / "rgb" / f"{i:06d}.jpg")
        d = np.full((192, 256), 0.5, "<f4")
        d[0, 0] = 0.0
        d.tofile(sd / "depth" / f"{i:06d}.f32")
        c = np.full((192, 256), 2, np.uint8)
        c[10:20, 10:20] = 0
        c.tofile(sd / "conf" / f"{i:06d}.u8")
        m = np.zeros((72, 96), np.uint8)
        if i not in empty_frames:
            s = side_px // 10
            m[36 - s:36 + s, 48 - s:48 + s] = label
            if i in border_frames:
                m[0:2, 48 - s:48 + s] = label
        Image.fromarray(m).save(sd / "gt/masks" / f"{i:06d}.png")
    (sd / "frames.jsonl").write_text("\n".join(json.dumps(r) for r in rows) + "\n")
    (sd / "meta.json").write_text(json.dumps({"formatVersion": 1}))
    (sd / "gt/masks/instances.json").write_text(json.dumps({str(label): {"name": "apple", "gt": True}}))
    return sd


def rec(idx, area=5000, elev=55.0, touches=False):
    return {"idx": idx, "area": area, "elev": elev, "touches_border": touches}


# ------------------------------------------------------------------------------------------------------------------------------ the rule
def test_camera_elevation_of_a_known_camera():
    for e in (15.0, 40.0, 66.6, 80.0):
        pos = 0.5 * np.array([np.cos(np.radians(e)), np.sin(np.radians(e)), 0.0])
        T = lookat_arkit(pos) @ ARKIT_TO_CV
        assert V.camera_elevation(T) == pytest.approx(e, abs=1e-9)


def test_even_picks_over_24_candidates():
    picks, tier, n = V.select_frames([rec(i) for i in range(24)], 12)
    assert [p["idx"] for p in picks] == [0, 2, 4, 6, 8, 10, 13, 15, 17, 19, 21, 23]
    assert tier == 2500
    assert n == 24


def test_the_rule_reads_the_midterm_code_expression():
    """The picks are exactly `byi[int(round(j)) for j in np.linspace(0, len(byi) - 1, k)]` of the candidates sorted by index (build_views.py --even)."""
    rs = [rec(i * 3 + 1) for i in range(17)]
    picks, _, _ = V.select_frames(rs, 12)
    byi = sorted(rs, key=lambda r: r["idx"])
    assert [p["idx"] for p in picks] == [byi[int(round(j))]["idx"] for j in np.linspace(0, len(byi) - 1, 12)]
    assert len({p["idx"] for p in picks}) == 12


def test_elevation_window_border_and_empty_masks_exclude_frames():
    rs = [rec(i) for i in range(24)]
    rs[22]["elev"], rs[23]["elev"] = 84.4, 84.7                                  # near-overhead: out of [15, 80]
    rs[3]["touches_border"] = True
    rs[5]["area"] = 0
    rs[7]["elev"] = 12.0
    picks, _, n = V.select_frames(rs, 12)
    assert n == 24 - 5
    assert not {22, 23, 3, 5, 7} & {p["idx"] for p in picks}


def test_area_tiers_are_used_in_order_and_fewer_than_k_returns_all():
    # 24 frames of 3000 px: tier 8000 gives none, tier 2500 gives 24
    picks, tier, n = V.select_frames([rec(i, area=3000) for i in range(24)], 12)
    assert tier == 2500 and n == 24 and len(picks) == 12
    # 24 frames of 900 px: tiers 8000, 2500, 1000 give none, tier 400 gives 24
    _, tier, n = V.select_frames([rec(i, area=900) for i in range(24)], 12)
    assert tier == 400 and n == 24
    # only 5 frames reach 100 px: all five, tier 100
    picks, tier, n = V.select_frames([rec(i, area=150 if i < 5 else 20) for i in range(24)], 12)
    assert tier == 100 and n == 5 and [p["idx"] for p in picks] == [0, 1, 2, 3, 4]
    # a large item: the top tier is kept
    _, tier, n = V.select_frames([rec(i, area=9000) for i in range(24)], 12)
    assert tier == 8000 and n == 24
    assert V.select_frames([], 12)[0] == []


def test_frame_record_border_test_is_the_build_views_one():
    m = np.zeros((V.H, V.W), bool)
    m[100:200, 100:200] = True
    assert not V.frame_record(0, np.eye(4), m)["touches_border"]
    m[100:200, V.W - 12:] = True                                                 # x.max() = 959 > 947
    assert V.frame_record(0, np.eye(4), m)["touches_border"]
    m = np.zeros((V.H, V.W), bool)
    m[100:200, 100:V.W - 12] = True                                              # x.max() = 947: allowed
    assert not V.frame_record(0, np.eye(4), m)["touches_border"]
    m[100:200, 100:V.W - 11] = True                                              # x.max() = 948: touches
    assert V.frame_record(0, np.eye(4), m)["touches_border"]
    assert V.frame_record(0, np.eye(4), None)["area"] == 0


# ------------------------------------------------------------------------------------------------------------------------------ the views
def test_gt_views_of_a_synthetic_scan(tmp_path):
    sd = make_scan(tmp_path, elevs=[55.0] * 20 + [84.0] * 4, side_px=60, border_frames=(2,), empty_frames=(9,))
    out = tmp_path / "views"
    V.run_gt([("s998123", str(sd))], out, "gt", 12)
    files = sorted(out.glob("gt__s998123__i1__f*.npz"))
    assert len(files) == 12
    rec_ = json.loads((out / "picks/gt__s998123__i1.json").read_text())
    assert rec_["n_picked"] == 12 and rec_["n_candidates"] == 24 - 4 - 1 - 1 and rec_["max_az_gap_deg"] is not None
    picked = [p["idx"] for p in rec_["picks"]]
    assert not {2, 9, 20, 21, 22, 23} & set(picked)
    z = np.load(files[0])
    assert z["rgb"].shape == (720, 960, 3) and z["rgb"].dtype == np.uint8
    assert z["mask"].shape == (720, 960) and z["mask"].dtype == bool and z["mask"].any()
    assert z["depth"].shape == (720, 960) and z["depth"].dtype == np.float32
    assert np.isnan(z["depth"][:3, :3]).all()                                    # depth[0, 0] == 0 -> NaN
    assert np.isnan(z["depth"][45:75, 45:75]).all()                              # confidence 0 block (rows / cols 10:20 of 192 x 256) -> NaN after the nearest resize (x 3.75)
    assert np.isfinite(z["depth"][400:420, 400:420]).all() and float(np.nanmedian(z["depth"])) == pytest.approx(0.5)
    assert np.allclose(z["K"], [[720.0, 0, 480.0], [0, 720.0, 360.0], [0, 0, 1.0]])   # K x (960 / 1920)
    assert z["T_cw"].shape == (4, 4) and int(z["item_id"]) == 1 and str(z["name"]) == "apple" and str(z["mask_src"]) == "gt"
    # a re-run does nothing (resumable by the picks file)
    n0 = len(list(out.glob("*.npz")))
    V.run_gt([("s998123", str(sd))], out, "gt", 12)
    assert len(list(out.glob("*.npz"))) == n0


def test_a_scene_of_the_sealed_block_is_refused(tmp_path):
    sd = make_scan(tmp_path)
    with pytest.raises(PermissionError):
        V.run_gt([("s996500", str(sd))], tmp_path / "v", "gt", 12)


def test_sam_views_use_the_replay_masks_of_the_named_instance(tmp_path):
    sd = make_scan(tmp_path, elevs=[55.0] * 24, side_px=60)
    replay = tmp_path / "replay" / "s998124" / "run1" / "masks_sam"
    replay.mkdir(parents=True)
    for i in range(24):
        m = np.zeros((72, 96), np.uint8)
        m[30:42, 42:54] = 3                                                      # the SAM instance of the item (id 3)
        m[0:5, 0:5] = 2                                                          # a phantom instance
        Image.fromarray(m).save(replay / f"{i:06d}.png")
    (replay / "instances.json").write_text(json.dumps({"2": {"name": "plate piece"}, "3": {"name": "apple"}}))
    items = tmp_path / "items.csv"
    with open(items, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["scene", "item_id", "scan_dir"])
        w.writeheader()
        w.writerow({"scene": "s998124", "item_id": 3, "scan_dir": str(sd)})
    out = tmp_path / "views"
    V.run_sam([r for r in csv.DictReader(open(items))], tmp_path / "replay", out, 12)
    files = sorted(out.glob("sam__s998124__i3__f*.npz"))
    assert len(files) == 12
    z = np.load(files[0])
    assert str(z["mask_src"]) == "sam" and str(z["name"]) == "apple"
    ys, xs = np.nonzero(z["mask"])
    assert ys.min() >= 30 * 10 and ys.max() < 42 * 10 and xs.min() >= 42 * 10 and xs.max() < 54 * 10        # the phantom corner is not in the mask


# ------------------------------------------------------------------------------------------------------------------------------ the azimuth diagnostics
def test_ray_centre_finds_the_common_point_and_gaps_are_circular():
    c = np.array([0.1, 0.0, -0.2])
    rays = []
    for az in np.radians([0, 70, 150, 200, 310]):
        o = c + 0.3 * np.array([np.cos(az), 0.8, np.sin(az)])
        d = (c - o) / np.linalg.norm(c - o)
        rays.append((o, d))
    assert np.allclose(V.ray_centre(rays), c, atol=1e-9)
    assert V.ray_centre(rays[:1]) is None
    assert V.circular_max_gap([0, 90, 180, 270]) == pytest.approx(90.0)
    assert V.circular_max_gap([350, 10]) == pytest.approx(340.0)               # the gap is measured around the circle: 10 -> 350 is 340 degrees
    assert V.circular_max_gap([5]) == 360.0 and V.circular_max_gap([]) is None
    cams = {i: c + 0.3 * np.array([np.cos(np.radians(a)), 0.8, np.sin(np.radians(a))]) for i, a in enumerate([0, 60, 120, 180, 240, 300])}
    out = V.azimuth_gaps(c, cams, cams)
    assert out["max_gap"] == pytest.approx(60.0) and out["pool_max_gap"] == pytest.approx(60.0)
    assert V.azimuth_gaps(None, cams)["max_gap"] is None


def test_the_picks_record_has_the_pool_gap(tmp_path):
    sd = make_scan(tmp_path, elevs=[55.0] * 24, side_px=60)
    V.run_gt([("s998125", str(sd))], tmp_path / "v", "gt", 12)
    r = json.loads((tmp_path / "v/picks/gt__s998125__i1.json").read_text())
    assert r["max_az_gap_deg"] is not None and r["pool_max_az_gap_deg"] is not None
    assert r["pool_max_az_gap_deg"] == pytest.approx(15.0, abs=0.5)              # 24 cameras evenly on the circle (the synthetic ring)
    assert r["max_az_gap_deg"] >= r["pool_max_az_gap_deg"] - 1e-9
