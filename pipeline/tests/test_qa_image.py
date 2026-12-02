"""Tests of synth.qa_image on tiny synthetic scenes built by a self-contained builder (no Blender)."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

from synth import qa_image as Q
from synth.qa_common import SceneData

W, H = 640, 480
N = 24
ITEM_BOX = {1: (60, 60), 2: (260, 60), 3: (60, 260)}      # top-left corners, items are 120 x 90 px


def _pose(i):
    a = 0.02 * i
    R = np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]])
    T = np.eye(4)
    T[:3, :3] = R
    T[:3, 3] = [0.01 * i, 0.0, 0.4]
    return T


def build(root: Path, faults=(), sid="s000001") -> Path:
    d = Path(root) / sid
    for sub in ("rgb", "depth", "smooth_depth", "conf", "gt/masks", "gt/seg_ids", "gt/depth_clean", "gt/amodal"):
        (d / sub).mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(0)
    yy, xx = np.mgrid[0:H, 0:W]
    block = lambda a: np.kron(a, np.ones((16, 16)))          # noqa: E731
    with open(d / "frames.jsonl", "w") as f:
        for i in range(N):
            T = _pose(i)
            f.write(json.dumps({"index": i, "timestamp": 0.1 * i, "intrinsics": [[500, 0, 320], [0, 500, 240], [0, 0, 1]],
                                "transform": T.tolist(), "imageWidth": W, "imageHeight": H, "depthWidth": 256,
                                "depthHeight": 192}) + "\n")
            img = np.stack([100 + 0.1 * xx, 110 + 0.05 * yy, 120 + 0 * xx], -1) + rng.normal(0, 4, (H, W, 3))
            seg = np.zeros((H, W), np.uint8)
            seg[200:480, 400:640] = 254
            amo = {}
            for k, (x0, y0) in ITEM_BOX.items():
                x0 += i % 5
                if "no_visible_item" in faults and k == 3:
                    continue
                sl = (slice(y0, y0 + 90), slice(x0, x0 + 120))
                seg[sl] = k
                tex = block(rng.normal(0, 35, (6, 8)))[:90, :120]
                if "magenta_item" in faults and k == 2:
                    img[sl] = (255, 0, 255)
                elif "flat_item" in faults and k == 2:
                    img[sl] = (150, 90, 60)
                else:
                    img[sl] = np.array([(180, 120, 60), (60, 160, 90), (90, 90, 200)][k - 1]) + tex[..., None]
                a = np.zeros((H, W), bool)
                a[max(0, y0 - 6):y0 + 96, max(0, x0 - 6):x0 + 126] = True
                if "amodal_outside" in faults and k == 1:
                    a = np.zeros((H, W), bool)
                    a[y0 - 6:y0 + 20, x0 - 6:x0 + 30] = True
                amo[k] = a
            if "black_frame" in faults and i == 5:
                img[:] = 0
            Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).save(d / "rgb" / f"{i:06d}.jpg", quality=90)
            food = np.where(seg >= 253, 0, seg).astype(np.uint8)
            if "mask_mismatch" in faults:
                food[0:200, 300:400] = 2
            Image.fromarray(seg).save(d / "gt/seg_ids" / f"{i:06d}.png")
            Image.fromarray(food).save(d / "gt/masks" / f"{i:06d}.png")
            clean = (0.4 + 0.1 * np.linspace(0, 1, 192)[:, None] + np.zeros((192, 256))).astype("<f4")
            dep = clean + rng.normal(0, 0.002, clean.shape).astype("<f4")
            if "nan_depth" in faults and i == 7:
                dep[10:20, 10:20] = np.nan
            if "wrong_depth" in faults:
                dep = dep + 0.2
            dep.astype("<f4").tofile(d / "depth" / f"{i:06d}.f32")
            dep.astype("<f4").tofile(d / "smooth_depth" / f"{i:06d}.f32")
            clean.tofile(d / "gt/depth_clean" / f"{i:06d}.f32")
            np.full(256 * 192, 2, np.uint8).tofile(d / "conf" / f"{i:06d}.u8")
            if i % 3 == 0:
                ids = np.array(sorted(amo), np.uint8)
                packed = np.stack([np.packbits(amo[k], -1) for k in ids]) if len(ids) else np.zeros((0, H, W // 8), np.uint8)
                np.savez(d / "gt/amodal" / f"{i:06d}.npz", ids=ids, masks=packed, width=W)
    items = [{"id": k, "name": f"food{k}", "category": f"cat{k}", "volume_ml": 100.0 * k, "mass_g": 50.0 * k,
              "frames_visible": N} for k in ITEM_BOX]
    gt = {"scene_id": sid, "items": items, "container": {"kind": "plate"},
          "world_to_arkit": np.eye(4).tolist(), "table_plane_arkit": {"normal": [0, 1, 0], "point": [0, 0, 0]}}
    (d / "gt.json").write_text(json.dumps(gt))
    (d / "meta.json").write_text(json.dumps({"savedFrames": N}))
    if "missing_frame" in faults:
        (d / "rgb" / "000004.jpg").unlink()
    return d


@pytest.fixture(scope="module")
def clean(tmp_path_factory):
    return build(tmp_path_factory.mktemp("clean"))


def run(path, **kw):
    sc = SceneData(path)
    out = {}
    for c in Q.CHECKS:
        out.update(c(sc, None, kw.get("thresh")))
    return out


def test_clean_scene_all_pass(clean):
    r = run(clean)
    assert set(r) == {"A1_files", "A2_frames_jsonl", "A3_gt_json", "A4_image_sizes", "D3_visible_in_amodal",
                      "D4_masks_vs_seg", "D5_item_visibility", "D6_item_footprint", "F1_exposure", "F2_depth_valid",
                      "F3_depth_vs_clean", "F4_magenta", "F5_item_texture", "F6_noise_fireflies", "F7_jpeg_size"}
    bad = {k: (v["status"], v["msg"]) for k, v in r.items() if v["status"] not in ("pass", "na")}
    assert not bad, bad


@pytest.mark.parametrize("fault,check,status", [
    ("missing_frame", "A1_files", {"fail"}),
    ("black_frame", "F1_exposure", {"fail"}),
    ("nan_depth", "F2_depth_valid", {"fail"}),
    ("magenta_item", "F4_magenta", {"fail"}),
    ("flat_item", "F5_item_texture", {"warn", "fail"}),
    ("no_visible_item", "D5_item_visibility", {"fail"}),
    ("amodal_outside", "D3_visible_in_amodal", {"fail"}),
    ("mask_mismatch", "D4_masks_vs_seg", {"fail"}),
    ("wrong_depth", "F3_depth_vs_clean", {"fail"}),
])
def test_fault_detected(tmp_path, fault, check, status):
    r = run(build(tmp_path, {fault}))
    assert r[check]["status"] in status, r[check]
    if fault in ("magenta_item", "flat_item"):
        assert 2 in r[check]["items"]
    if fault == "no_visible_item":
        assert 3 in r[check]["items"]
    if fault == "black_frame":
        assert 5 in r[check]["frames"]


def test_thresh_override_and_robustness(clean, tmp_path):
    r = Q.CHECKS[4](SceneData(clean), None, {"amodal_outside_frac": {"warn": -1.0, "fail": -0.5}})
    assert r["D3_visible_in_amodal"]["status"] == "fail"           # thresholds are read at call time
    broken = tmp_path / "s9"
    (broken / "rgb").mkdir(parents=True)
    (broken / "gt.json").write_text("{not json")
    r = run(broken)                                                  # nothing raises on a broken scene
    assert r["A1_files"]["status"] == "fail" and r["A3_gt_json"]["status"] == "fail"
    assert all(v["status"] in ("pass", "warn", "fail", "na") for v in r.values())


def test_sheets(tmp_path):
    ok = SceneData(build(tmp_path / "a", sid="s000001"))
    bad = SceneData(build(tmp_path / "b", {"magenta_item"}, sid="s000002"))
    entries = []
    for sc in (ok, bad):
        chk = run(sc.dir)
        st = "fail" if any(v["status"] == "fail" for v in chk.values()) else "pass"
        entries.append((sc, {"scene": sc.id, "status": st, "checks": chk}))
    assert entries[1][1]["status"] == "fail"
    p = tmp_path / "scene.jpg"
    Q.make_scene_sheet(bad, entries[1][1], p)
    im = Image.open(p)
    assert im.size[0] >= 960 and im.size[1] >= 720
    q = tmp_path / "set.jpg"
    Q.make_set_sheet(entries, q, thumb=(160, 120), cols=2)
    assert Image.open(q).size[0] == 320


def test_f6_noise(tmp_path):
    d = build(tmp_path)
    assert Q.CHECKS[-2](SceneData(d))["F6_noise_fireflies"]["status"] == "pass"
    p = d / "rgb" / "000000.jpg"
    a = np.asarray(Image.open(p).convert("RGB")).astype(float)
    a += np.random.default_rng(1).normal(0, 15, a.shape)
    Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(p, quality=95)
    r = Q.CHECKS[-2](SceneData(d))["F6_noise_fireflies"]
    assert r["status"] == "fail" and 0 in r["frames"], r
