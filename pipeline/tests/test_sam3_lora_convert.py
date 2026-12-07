import json
import sys
import types

import numpy as np
import pytest
torch = pytest.importorskip("torch")                                       # torch is a cluster-environment library (not installed on every machine)
from PIL import Image

from eval.sam3_lora import convert
from foodscan import segment

H, W = 16, 20
NAMES = [f"item {c}" for c in "abcdefghijklmn"] + ["mac and cheese"]   # 15 names: the 12-prompt cap must bite


def _scene(tmp_path, names=NAMES, container="plate"):
    sd = tmp_path / "scan"
    (sd / "rgb").mkdir(parents=True)
    (sd / "gt/masks").mkdir(parents=True)
    (sd / "gt/container").mkdir(parents=True)
    inst = {}
    for f in range(2):
        Image.fromarray(np.zeros((H, W, 3), np.uint8)).save(sd / f"rgb/{f:06d}.jpg")
        m = np.zeros((H, W), np.uint8)
        for i in range(len(names)):
            m[i, 2:6] = i + 1                      # instance i+1 is a stripe on row i
        Image.fromarray(m).save(sd / f"gt/masks/{f:06d}.png")
        c = np.zeros((H, W), np.uint8)
        c[15, :] = 255                              # container on the last row (disjoint from the stripes)
        Image.fromarray(c).save(sd / f"gt/container/{f:06d}.png")
    for i, n in enumerate(names):
        inst[str(i + 1)] = {"name": n, "concept_index": i, "mean_score": 1.0, "gt": True}
    (sd / "gt/masks/instances.json").write_text(json.dumps(inst))
    (sd / "gt.json").write_text(json.dumps({"container": {"kind": container}}))
    return sd


def _dec(r):
    return convert.rle_decode(r)


def test_prompts_match_inference(tmp_path):
    sd = _scene(tmp_path)
    recs = convert.scene_to_records(sd, [0, 1])
    got = {r["prompt"] for r in recs if r["kind"] == "name"}
    want = set(segment.prompt_names(sorted(NAMES), 12, False))
    assert got == want and len(got) == 12
    assert "and cheese" not in got or "and cheese" in want      # same string function as inference, incl. its truncation


def test_generic_prompt_targets_all_food(tmp_path):
    sd = _scene(tmp_path)
    (rec,) = [r for r in convert.scene_to_records(sd, [0]) if r["prompt"] == "single food item"]
    assert len(rec["masks"]) == len(NAMES)                  # every food instance, even the ones whose name prompt is capped out
    cont = np.zeros((H, W), bool); cont[15, :] = True
    assert all(not (_dec(m) & cont).any() for m in rec["masks"])
    assert np.array_equal(_dec(rec["hard_neg"][0]), cont)    # container is the hard negative


def test_container_concepts_positive(tmp_path):
    sd = _scene(tmp_path, container="bowl")
    recs = [r for r in convert.scene_to_records(sd, [1]) if r["kind"] == "container"]
    assert [r["prompt"] for r in recs] == ["bowl"]
    cont = np.zeros((H, W), bool); cont[15, :] = True
    assert len(recs[0]["masks"]) == 1 and np.array_equal(_dec(recs[0]["masks"][0]), cont)
    assert recs[0]["image"].endswith("rgb/000001.jpg")


def test_rle_roundtrip():
    rng = np.random.default_rng(0)
    cases = [np.zeros((7, 9), bool), np.ones((7, 9), bool), rng.random((33, 41)) > 0.5, rng.random((300, 250)) > 0.99]
    for m in cases:
        r = convert.rle_encode(m)
        assert r["size"] == list(m.shape) and isinstance(r["counts"], str)
        assert np.array_equal(_dec(r), m)


def test_lora_none_is_stock(monkeypatch):
    calls = {}
    model = types.SimpleNamespace(backbone=types.SimpleNamespace(half=lambda: None), to=lambda d: model)
    sm = types.ModuleType("sam3.model_builder")
    sm.build_sam3_image_model = lambda **kw: calls.setdefault("build", kw) and model
    sp = types.ModuleType("sam3.model.sam3_image_processor")
    sp.Sam3Processor = lambda m, device, confidence_threshold: types.SimpleNamespace()
    for n, mod in [("sam3", types.ModuleType("sam3")), ("sam3.model", types.ModuleType("sam3.model")),
                   ("sam3.model_builder", sm), ("sam3.model.sam3_image_processor", sp)]:
        monkeypatch.setitem(sys.modules, n, mod)
    monkeypatch.setattr(segment, "load_adapter", lambda *a, **k: pytest.fail("adapter touched on the stock path"))
    segment.Sam3ImageBackend(device="cpu")
    assert calls["build"] == {"device": "cpu"}               # exactly the stock builder call


def test_load_adapter_merges_like_lora(tmp_path):
    torch.manual_seed(0)
    d, r, alpha = 8, 2, 4.0
    net = torch.nn.ModuleDict({"attn": torch.nn.MultiheadAttention(d, 2, batch_first=True), "ff": torch.nn.Linear(d, d)})
    w0 = {k: v.clone() for k, v in net.state_dict().items()}
    A = {n: torch.randn(d, r) for n in ("attn.q_proj", "attn.v_proj", "attn.out_proj", "ff")}
    B = {n: torch.randn(r, d) for n in A}
    state = {}
    for n in A:
        state[f"{n}.lora.lora_A"], state[f"{n}.lora.lora_B"] = A[n], B[n]
    p = tmp_path / "a.pt"
    torch.save({"alpha": alpha, "rank": r, "state": state}, p)
    segment.load_adapter(net, p)
    s = alpha / r
    dl = lambda n: (A[n] @ B[n]).T * s                       # noqa: E731
    sd = net.state_dict()
    assert torch.allclose(sd["attn.in_proj_weight"][:d], w0["attn.in_proj_weight"][:d] + dl("attn.q_proj"))
    assert torch.equal(sd["attn.in_proj_weight"][d:2 * d], w0["attn.in_proj_weight"][d:2 * d])   # k untouched
    assert torch.allclose(sd["attn.in_proj_weight"][2 * d:], w0["attn.in_proj_weight"][2 * d:] + dl("attn.v_proj"))
    assert torch.allclose(sd["attn.out_proj.weight"], w0["attn.out_proj.weight"] + dl("attn.out_proj"))
    assert torch.allclose(sd["ff.weight"], w0["ff.weight"] + dl("ff"))
    with pytest.raises(KeyError):
        segment.load_adapter(net, _bad(tmp_path))


def _bad(tmp_path):
    p = tmp_path / "bad.pt"
    torch.save({"alpha": 2.0, "rank": 2, "state": {"nope.lora.lora_A": torch.zeros(8, 2), "nope.lora.lora_B": torch.zeros(2, 8)}}, p)
    return p


def test_rle_matches_pycocotools_string():
    # expected string produced by pycocotools.mask.encode on Bouchet (envs/thesis, pycocotools 2.0.11)
    m = np.zeros((3, 5), bool); m[2, 0] = True; m[0, 1] = True; m[1, 3] = True; m[:, 4] = True
    assert convert.rle_encode(m)["counts"] == "226OK2"


def test_load_adapter_rejects_incomplete_or_foreign_keys(tmp_path):
    net = torch.nn.ModuleDict({"ff": torch.nn.Linear(8, 8)})
    a, b = torch.zeros(8, 2), torch.zeros(2, 8)
    for i, st in enumerate([{"ff.lora.lora_A": a},                                    # B missing
                            {"ff.lora.lora_B": b},                                    # A missing
                            {"ff.lora.lora_A": a, "ff.lora.lora_B": b, "ff.bias": a}]):  # foreign key silently ignored before
        p = tmp_path / f"x{i}.pt"
        torch.save({"alpha": 2.0, "rank": 2, "state": st}, p)
        with pytest.raises(KeyError):
            segment.load_adapter(net, p)


def test_write_coco_survives_dangling_symlink(tmp_path):
    sd = _scene(tmp_path, names=NAMES[:2])
    recs = convert.scene_to_records(sd, [0])
    out = tmp_path / "coco"
    (out / "train").mkdir(parents=True)
    import os
    os.symlink(tmp_path / "gone.jpg", out / "train" / f"{recs[0]['scene']}_000000.jpg")   # dangling from an earlier run
    convert.write_coco(recs, out, "train")
    assert (out / "train" / f"{recs[0]['scene']}_000000.jpg").exists()
