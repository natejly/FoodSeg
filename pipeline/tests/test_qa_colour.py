"""synth.qa_colour on synthetic scenes: shading-only render passes, a hue-rotated render warns."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from PIL import Image

from synth import qa_colour as C
from synth import qa_gate
from synth.qa_common import SceneData

W, H, N = 160, 120, 6


def _texture(path: Path) -> None:
    rng = np.random.default_rng(1)
    lab = np.stack([np.full((64, 64), 55.0), np.full((64, 64), 22.0), np.full((64, 64), 38.0)], -1)   # orange-brown
    lab += rng.normal(0, 4, lab.shape)
    # right half of the atlas is unused grey fill the UVs never touch
    lab[:, 32:] = [60.0, 0.0, 0.0]
    Image.fromarray((C.lab_to_rgb(lab) * 255 + 0.5).astype(np.uint8)).save(path)


def _asset(root: Path) -> dict:
    d = root / "asset"
    d.mkdir()
    _texture(d / "tex.png")
    (d / "m.mtl").write_text("newmtl a\nmap_Kd tex.png\n")
    (d / "m.obj").write_text("mtllib m.mtl\nv 0 0 0\nv 1 0 0\nv 1 1 0\nv 0 1 0\n"
                             "vt 0.02 0.02\nvt 0.48 0.02\nvt 0.48 0.98\nvt 0.02 0.98\nf 1/1 2/2 3/3 4/4\n")
    return {"a1": {"id": "a1", "path": str(d / "m.obj")}}


def _scene(root: Path, sid: str, rot_deg: float, shade: float) -> Path:
    """Item 1 = left box, item 2 = right box, both the texture colour; item 2 hue-rotated by rot_deg, both darkened."""
    d = root / sid
    for s in ("rgb", "gt/masks"):
        (d / s).mkdir(parents=True)
    (d / "meta.json").write_text(json.dumps({"savedFrames": N}))
    (d / "gt.json").write_text(json.dumps({"items": [
        {"id": 1, "name": "brownie", "asset_id": "a1"}, {"id": 2, "name": "brownie2", "asset_id": "a1"}]}))
    base = np.array([55.0, 22.0, 38.0])
    th = np.radians(rot_deg)
    ab = np.array([[np.cos(th), -np.sin(th)], [np.sin(th), np.cos(th)]]) @ base[1:]
    rng = np.random.default_rng(2)
    mask = np.zeros((H, W), np.uint8)
    mask[20:100, 10:70] = 1
    mask[20:100, 90:150] = 2
    for i in range(N):
        img = np.full((H, W, 3), 0.8)
        for k, lab0 in ((1, base), (2, np.r_[base[0], ab])):
            lab = np.broadcast_to(lab0, (H, W, 3)).copy()
            lab[..., 0] *= shade                                      # lighting: darker, chroma scales a bit with it
            lab[..., 1:] *= (0.85 + 0.3 * shade)
            lab += rng.normal(0, 2, lab.shape)
            img = np.where((mask == k)[..., None], C.lab_to_rgb(lab), img)
        Image.fromarray((img * 255 + 0.5).astype(np.uint8)).save(d / "rgb" / f"{i:06d}.jpg", quality=95)
        Image.fromarray(mask).save(d / "gt" / "masks" / f"{i:06d}.png")
    return d


def test_lab_roundtrip():
    rgb = np.random.default_rng(0).random((50, 3))
    assert np.abs(C.lab_to_rgb(C.rgb_to_lab(rgb)) - rgb).max() < 1e-6


def test_texture_uses_only_referenced_texels(tmp_path):
    assets = _asset(tmp_path)
    tx = C.texture_mean_lab(assets["a1"]["path"])
    assert 0.35 < tx["uv_cov"] < 0.55                       # left ~half of the atlas
    assert abs(tx["lab"][1] - 22) < 2 and abs(tx["lab"][2] - 38) < 2     # not diluted by the grey half


def test_good_vs_rotated(tmp_path):
    assets = _asset(tmp_path)
    scene = SceneData(_scene(tmp_path, "s000001", rot_deg=70, shade=0.7))
    good = C.item_colour(scene, scene.items[0], assets)
    bad = C.item_colour(scene, scene.items[1], assets)
    assert good["status"] == bad["status"] == "ok", (good, bad)
    assert good["hue_shift_deg"] < 8 and good["dL"] < -10               # shading only
    assert 60 < bad["hue_shift_deg"] < 80


def test_gate_check_warns_only_for_rotated(tmp_path):
    assets = _asset(tmp_path)
    ok_scene = _scene(tmp_path, "s000002", rot_deg=0, shade=0.7)
    bad_scene = _scene(tmp_path, "s000003", rot_deg=65, shade=0.7)
    r_ok = C.h1_item_colour(SceneData(ok_scene), assets, qa_gate.THRESHOLDS)["H1_item_colour"]
    r_bad = C.h1_item_colour(SceneData(bad_scene), assets, qa_gate.THRESHOLDS)["H1_item_colour"]
    assert r_ok["status"] == "pass", r_ok
    assert r_bad["status"] == "warn" and r_bad["items"] == [2], r_bad
    assert C.h1_item_colour(SceneData(bad_scene), None)["H1_item_colour"]["status"] == "na"
    assert C.h1_item_colour in qa_gate._all_checks()
