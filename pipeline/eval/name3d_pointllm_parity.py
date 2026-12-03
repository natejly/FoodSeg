"""Parity check of eval.name3d_pointllm's PointBERT backbone against the reference implementation of the PointLLM repository (docs/NAME_3D.md A3).  CPU.

    python -m eval.name3d_pointllm_parity --repo DIR_WITH_pointllm_src --model DIR --pts pts_1.npz

The reference modules (pointllm/model/pointbert/{point_encoder,dvae,misc,logger,checkpoint}.py) were read before import (no network / process / file-writing calls; their only
imports beyond torch / timm are matplotlib and termcolor, replaced here by stubs).  Both backbones get the same checkpoint tensors, the same input and the same FPS start index;
the max absolute difference of the 513 x 384 outputs is printed.  Exit code 1 if it exceeds 1e-3.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import sys
import types
from pathlib import Path

import numpy as np
import torch


def _stub(name: str, **attrs):
    m = types.ModuleType(name)
    m.__dict__.update(attrs)
    sys.modules[name] = m
    return m


def load_reference(repo: Path):
    for n in ("matplotlib", "matplotlib.pyplot", "mpl_toolkits", "mpl_toolkits.mplot3d"):
        _stub(n, Axes3D=object, colored=lambda s, *a, **k: s)
    _stub("termcolor", colored=lambda s, *a, **k: s)
    base = repo / "pointllm" / "model" / "pointbert"
    pkg = types.ModuleType("pbert")
    pkg.__path__ = [str(base)]
    sys.modules["pbert"] = pkg
    for mod in ("misc", "logger", "checkpoint", "dvae", "point_encoder"):
        spec = importlib.util.spec_from_file_location(f"pbert.{mod}", base / f"{mod}.py")
        m = importlib.util.module_from_spec(spec)
        sys.modules[f"pbert.{mod}"] = m
        spec.loader.exec_module(m)
    return sys.modules["pbert.point_encoder"].PointTransformer


def main(argv=None) -> int:
    from eval import name3d_pointllm as P
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", type=Path, required=True)
    ap.add_argument("--model", type=Path, required=True)
    ap.add_argument("--pts", type=Path, required=True)
    a = ap.parse_args(argv)
    Ref = load_reference(a.repo)
    cfg = types.SimpleNamespace(trans_dim=384, depth=12, drop_path_rate=0.1, cls_dim=40, num_heads=6, group_size=32, num_group=512, encoder_dims=256, point_dims=6)
    ref = Ref(cfg, use_max_pool=False).eval()
    mine = P.PointParts(4096)
    idx = json.loads((a.model / "pytorch_model.bin.index.json").read_text())["weight_map"]
    shard = sorted({v for k, v in idx.items() if k.startswith("model.point_backbone.") or k.startswith("model.point_proj.")})
    sd = {}
    for s in shard:
        for k, v in torch.load(a.model / s, map_location="cpu", weights_only=True).items():
            if k.startswith("model.point_backbone."):
                sd[k[len("model.point_backbone."):]] = v.float()
    r1 = ref.load_state_dict(sd, strict=False)
    r2 = mine.point_backbone.load_state_dict(sd, strict=False)
    print("reference load: missing", r1.missing_keys[:4], "unexpected", r1.unexpected_keys[:4])
    print("mine load: missing", r2.missing_keys[:4], "unexpected", r2.unexpected_keys[:4])
    mine = mine.eval()
    pc = torch.from_numpy(P.load_point_cloud(a.pts, "swapyz", 0)).unsqueeze(0)
    with torch.no_grad():
        torch.manual_seed(123)
        o_ref = ref(pc)
        o_me = mine.point_backbone(pc, torch.Generator().manual_seed(123))
    d = float((o_ref - o_me).abs().max())
    print("output shapes", tuple(o_ref.shape), tuple(o_me.shape), "max abs diff", d, "ref abs mean", float(o_ref.abs().mean()))
    return 0 if d < 1e-3 else 1


if __name__ == "__main__":
    sys.exit(main())
