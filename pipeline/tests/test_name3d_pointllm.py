import numpy as np
import pytest

torch = pytest.importorskip("torch")

from eval import name3d_pointllm as P


def test_point_backbone_shape_and_key_names():
    parts = P.PointParts(64).eval()
    keys = set(parts.state_dict())
    for k in ("point_backbone.encoder.first_conv.0.weight", "point_backbone.reduce_dim.weight", "point_backbone.cls_token", "point_backbone.cls_pos",
              "point_backbone.pos_embed.0.weight", "point_backbone.blocks.blocks.0.attn.qkv.weight", "point_backbone.blocks.blocks.11.mlp.fc2.bias",
              "point_backbone.blocks.blocks.0.norm1.weight", "point_backbone.norm.bias", "point_proj.0.weight", "point_proj.2.weight", "point_proj.4.weight"):
        assert k in keys, k
    assert "point_backbone.blocks.blocks.0.attn.qkv.bias" not in keys                  # qkv_bias=False in the checkpoint
    x = torch.rand(1, 700, 6)
    g = torch.Generator().manual_seed(0)
    with torch.no_grad():
        f = parts.point_proj(parts.point_backbone(x, g))
    assert f.shape == (1, 513, 64)


def test_prompt_and_cleaning():
    p = P.prompt_for("What is this?")
    assert p.startswith("A chat between a curious user") and " USER: <point_start>" in p and p.count("<point_patch>") == 513
    assert p.endswith("<point_end>\nWhat is this? ASSISTANT:")
    assert P.clean_answer("This is a chicken nugget with a crispy coating.") == "chicken nugget"
    assert P.clean_answer("It looks like an apple, red and round") == "apple"
    assert P.clean_answer("Sweet potato</s>") == "sweet potato"
    assert P.clean_answer("a very long and descriptive name of some thing here and there") == "very long and descriptive name"


def test_load_point_cloud(tmp_path):
    rng = np.random.default_rng(0)
    np.savez(tmp_path / "p.npz", xyz=rng.normal(size=(300, 3)).astype(np.float32) + 5, rgb=np.full((300, 3), 255, np.uint8))
    a = P.load_point_cloud(tmp_path / "p.npz", "asis", 1)
    assert a.shape == (P.NPOINTS, 6) and abs(np.linalg.norm(a[:, :3], axis=1).max() - 1) < 1e-5 and np.allclose(a[:, 3:], 1.0)
