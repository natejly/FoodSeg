"""--mesh-only (spec_hard.enable_mesh_only): scenes of scanned meshes only; the default hard preset is untouched."""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

# sha256 of the default hard-preset specs (primitives, rng [0, i], i < 8) as produced by commit dc3763b4,
# i.e. before --mesh-only existed: the flag must not change any existing preset
GOLDEN = "d281882a112ec2df718ad8b96c94add9245f7a17d2a387b829f0f08fe3c1d9d4"


def _digest(assets, tmp_path) -> str:
    from synth.spec_hard import sample_scene_hard
    h = hashlib.sha256()
    for i in range(8):
        sp = sample_scene_hard(np.random.default_rng([0, i]), assets, tmp_path / f"s{i}", f"s{i:06d}", n_views=4, res_scale=0.25)
        rec = {"style": sp["style"], "ct": {k: v for k, v in sp["container"].items() if k != "mesh"}, "ff": sp["fill_fraction"],
               "items": [(it["name"], it["scale"], it.get("init_location"), it.get("init_euler"), it["shape"]) for it in sp["items"]],
               "meal": dict(sp["meal"]), "cam": sp["camera"]["c2w"][0]}
        h.update(json.dumps(rec, sort_keys=True, default=lambda o: o.tolist() if hasattr(o, "tolist") else str(o)).encode())
    return h.hexdigest()


def test_default_hard_preset_unchanged(tmp_path):
    from synth import spec_hard
    from synth.assets import build_primitives
    assert spec_hard.MESH_ONLY is None
    assert _digest(build_primitives(tmp_path / "prims", n_per=2), tmp_path) == GOLDEN


def test_batch_flags_default_off(monkeypatch):
    import synth.batch as batch
    from synth import spec_hard
    seen = {}

    def stop(path):
        seen["loaded"] = True
        raise SystemExit(0)
    monkeypatch.setattr(sys, "argv", ["batch", "--assets", "a.jsonl", "--root", "r"])
    monkeypatch.setattr(batch, "load_index", stop)
    with pytest.raises(SystemExit):
        batch.main()
    assert seen["loaded"] and spec_hard.MESH_ONLY is None      # reached asset loading with the flag off
    monkeypatch.setattr(sys, "argv", ["batch", "--assets", "a.jsonl", "--root", "r", "--preset", "hard", "--mesh-only", "--mesh-dish", "bowl"])
    with pytest.raises(SystemExit):
        batch.main()
    assert spec_hard.MESH_ONLY["dish"] == "bowl"
    spec_hard.MESH_ONLY = None


def _fake_assets():
    cats = ["burger", "steak", "pancake", "cookies", "broccoli", "sushi", "peach", "tofu", "waffle", "kiwi"]
    out = []
    for k, cat in enumerate(cats):
        for j in range(2):
            ext = [0.05 + 0.006 * k, 0.045 + 0.005 * k, 0.02 + 0.003 * j]
            out.append({"id": f"mf3d_{cat}_{j}", "source": "metafood3d", "name": cat, "category": cat, "object": f"{cat}_{j}",
                        "path": f"/x/{cat}_{j}.obj", "fmt": "obj", "to_m": 1e-3, "volume_ml": 60.0 + 10 * k, "mass_g": 70.0,
                        "procedural": False, "generated": False, "watertight": True, "volume_ok": True,
                        "container_shaped": False, "extent_m": ext, "up_axis": "Z", "serve": "plated", "kcal": 100.0})
    return out


def test_mesh_only_scenes(tmp_path):
    from synth import spec_hard
    from synth.spec_hard import sample_scene_hard
    spec_hard.enable_mesh_only("alternate", (2, 4), (0.9, 1.15))
    try:
        kinds = []
        for i in range(10):
            sp = sample_scene_hard(np.random.default_rng([9, i]), _fake_assets(), tmp_path / f"s{i}", f"s9{i:05d}", n_views=4, res_scale=0.25)
            assert sp["meal"]["source"] == "mesh_only"
            assert sp["container"]["kind"] == ("plate" if i % 2 == 0 else "bowl")
            kinds.append(sp["container"]["kind"])
            assert 1 <= len(sp["items"]) <= 4
            for it in sp["items"]:
                assert not it["procedural"] and it["source"] == "metafood3d" and it["shape"]["kind"] == "single"
                assert 0.5 <= it["scale"] <= 1.15 + 1e-9
            assert len({it["asset_id"] for it in sp["items"]}) == len(sp["items"])
            assert not sp.get("heap")
        assert set(kinds) == {"plate", "bowl"}
        assert any(len(json.loads((tmp_path / f"s{i}" / "spec.json").read_text())["items"]) >= 2 for i in range(10))
    finally:
        spec_hard.MESH_ONLY = None
