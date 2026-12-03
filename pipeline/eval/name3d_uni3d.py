"""Arm D1: zero-shot naming of an instance's coloured point cloud with Uni3D (docs/NAME_3D.md, A2 / A3).  GPU.

    python -m eval.name3d_uni3d --n3d BUNDLE_N3D --b0 BUNDLE_B0 --out OUT --uni3d DIR --clip DIR --sizes ti,s,b,l --orient asis,swapyz --split dev --srcs gt,sam

The point-encoder is re-implemented from the repository's `models/point_encoder.py` and `models/uni3d.py` (https://github.com/baaivision/Uni3D, MIT; the files were READ
before use and nothing from the repository is executed): the CUDA op `pointnet2_ops` (farthest point sampling, gather) is replaced by pure torch (FPS starting at point 0, like
the CUDA kernel), the transformer blocks come from timm (`eva02_{tiny,small}_patch14_224`, `eva02_{base,large}_patch14_448`, random init then the checkpoint).
Inference settings of the repo's scripts/inference.sh: 10 000 points, 512 groups of 64, patch encoder dim 512, embedding dim 1024; points centred and scaled into the unit
sphere (data/utils/data.py normalize_pc), colours in [0, 1]; the checkpoint is `torch.load(..., weights_only=True)["module"]`.
Text side: the OpenCLIP EVA02-E-14-plus text tower (weights from the safetensors file; the vision tower is dropped), class embedding = mean over the repo's 64 prompt templates
(data/templates.json "modelnet40_64") of the normalised text embeddings, re-normalised.
Orientation: 'asis' keeps the exported world frame (Y up); 'swapyz' swaps the Y and Z coordinates as the repo's evaluation loaders do for OpenShape data (z-up training data).
Output OUT/retrieval_uni3d.json = {src: {scene: {key: {"<size>_<orient>": {"V1": top-30, "V2": top-10}}}}} (the format eval.name3d_score reads).
"""
from __future__ import annotations

import argparse
import json
import time
import zlib
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn

NPOINTS, NUM_GROUP, GROUP_SIZE, ENC_DIM, EMBED_DIM = 10000, 512, 64, 512, 1024
SIZES = {"ti": ("eva02_tiny_patch14_224", 192), "s": ("eva02_small_patch14_224", 384), "b": ("eva02_base_patch14_448", 768), "l": ("eva02_large_patch14_448", 1024)}
TEMPLATES64 = None


def fps(xyz: torch.Tensor, n: int) -> torch.Tensor:
    """Farthest point sampling, B x N x 3 -> indices B x n; starts at point 0 (the CUDA kernel of pointnet2_ops does too)."""
    B, N, _ = xyz.shape
    idx = torch.zeros(B, n, dtype=torch.long, device=xyz.device)
    dist = torch.full((B, N), 1e10, device=xyz.device)
    far = torch.zeros(B, dtype=torch.long, device=xyz.device)
    ar = torch.arange(B, device=xyz.device)
    for i in range(n):
        idx[:, i] = far
        c = xyz[ar, far].unsqueeze(1)
        d = ((xyz - c) ** 2).sum(-1)
        dist = torch.minimum(dist, d)
        far = dist.argmax(-1)
    return idx


def knn_point(nsample: int, xyz: torch.Tensor, new_xyz: torch.Tensor) -> torch.Tensor:
    d = -2 * new_xyz @ xyz.transpose(1, 2) + (new_xyz ** 2).sum(-1, keepdim=True) + (xyz ** 2).sum(-1).unsqueeze(1)
    return torch.topk(d, nsample, dim=-1, largest=False, sorted=False).indices


class Group(nn.Module):
    def __init__(self, num_group: int, group_size: int):
        super().__init__()
        self.num_group, self.group_size = num_group, group_size

    def forward(self, xyz: torch.Tensor, color: torch.Tensor):
        B, N, _ = xyz.shape
        center = torch.gather(xyz, 1, fps(xyz, self.num_group).unsqueeze(-1).expand(-1, -1, 3))        # B G 3
        idx = knn_point(self.group_size, xyz, center)                                                   # B G M
        base = torch.arange(B, device=xyz.device).view(-1, 1, 1) * N
        flat = (idx + base).view(-1)
        nb = xyz.reshape(B * N, -1)[flat].view(B, self.num_group, self.group_size, 3)
        nc = color.reshape(B * N, -1)[flat].view(B, self.num_group, self.group_size, 3)
        nb = nb - center.unsqueeze(2)
        return nb, center, torch.cat((nb, nc), dim=-1)


class Encoder(nn.Module):
    def __init__(self, encoder_channel: int):
        super().__init__()
        self.encoder_channel = encoder_channel
        self.first_conv = nn.Sequential(nn.Conv1d(6, 128, 1), nn.BatchNorm1d(128), nn.ReLU(inplace=True), nn.Conv1d(128, 256, 1))
        self.second_conv = nn.Sequential(nn.Conv1d(512, 512, 1), nn.BatchNorm1d(512), nn.ReLU(inplace=True), nn.Conv1d(512, encoder_channel, 1))

    def forward(self, pg: torch.Tensor):
        bs, g, n, _ = pg.shape
        pg = pg.reshape(bs * g, n, 6)
        f = self.first_conv(pg.transpose(2, 1))
        fg = torch.max(f, dim=2, keepdim=True)[0]
        f = torch.cat([fg.expand(-1, -1, n), f], dim=1)
        f = self.second_conv(f)
        return torch.max(f, dim=2, keepdim=False)[0].reshape(bs, g, self.encoder_channel)


class PointcloudEncoder(nn.Module):
    def __init__(self, point_transformer: nn.Module, pc_feat_dim: int, embed_dim: int = EMBED_DIM, group_size: int = GROUP_SIZE, num_group: int = NUM_GROUP,
                 enc_dim: int = ENC_DIM):
        super().__init__()
        self.trans_dim, self.embed_dim = pc_feat_dim, embed_dim
        self.group_divider = Group(num_group, group_size)
        self.encoder = Encoder(enc_dim)
        self.encoder2trans = nn.Linear(enc_dim, pc_feat_dim)
        self.trans2embed = nn.Linear(pc_feat_dim, embed_dim)
        self.cls_token = nn.Parameter(torch.zeros(1, 1, pc_feat_dim))
        self.cls_pos = nn.Parameter(torch.randn(1, 1, pc_feat_dim))
        self.pos_embed = nn.Sequential(nn.Linear(3, 128), nn.GELU(), nn.Linear(128, pc_feat_dim))
        self.patch_dropout = nn.Identity()
        self.visual = point_transformer

    def forward(self, pts: torch.Tensor, colors: torch.Tensor):
        _, center, features = self.group_divider(pts, colors)
        tok = self.encoder2trans(self.encoder(features))
        cls = self.cls_token.expand(tok.size(0), -1, -1)
        cls_pos = self.cls_pos.expand(tok.size(0), -1, -1)
        pos = self.pos_embed(center)
        x = torch.cat((cls, tok), dim=1) + torch.cat((cls_pos, pos), dim=1)
        x = self.patch_dropout(x)
        x = self.visual.pos_drop(x)
        for blk in self.visual.blocks:
            x = blk(x)
        x = self.visual.fc_norm(self.visual.norm(x[:, 0, :]))
        return self.trans2embed(x)


class Uni3D(nn.Module):
    def __init__(self, point_encoder: nn.Module):
        super().__init__()
        self.logit_scale = nn.Parameter(torch.ones([]) * np.log(1 / 0.07))
        self.point_encoder = point_encoder

    def encode_pc(self, pc: torch.Tensor):
        return self.point_encoder(pc[:, :, :3].contiguous(), pc[:, :, 3:].contiguous())


def build(size: str, ckpt: Path, device: str):
    import timm
    name, dim = SIZES[size]
    visual = timm.create_model(name, pretrained=False, drop_path_rate=0.0)
    model = Uni3D(PointcloudEncoder(visual, dim))
    sd = torch.load(ckpt, map_location="cpu", weights_only=True)["module"]
    sd = {(k[len("module."):] if k.startswith("module.") else k): v for k, v in sd.items()}
    missing, unexpected = model.load_state_dict(sd, strict=False)
    if missing or unexpected:
        raise RuntimeError(f"state dict mismatch: missing {missing[:5]} ({len(missing)}), unexpected {unexpected[:5]} ({len(unexpected)})")
    return model.to(device).eval(), sum(p.numel() for p in model.parameters())


def load_points(path: Path, orient: str, rng) -> np.ndarray:
    z = np.load(path)
    xyz, rgb = z["xyz"].astype(np.float64), z["rgb"].astype(np.float32) / 255.0
    sel = rng.choice(len(xyz), NPOINTS, replace=len(xyz) < NPOINTS)
    xyz, rgb = xyz[sel], rgb[sel]
    if orient == "swapyz":
        xyz[:, [1, 2]] = xyz[:, [2, 1]]
    xyz = xyz - xyz.mean(0)
    m = np.linalg.norm(xyz, axis=1).max()
    xyz = xyz / m if m > 1e-6 else np.zeros_like(xyz)
    return np.concatenate([xyz, rgb], 1).astype(np.float32)


def text_features(clip_dir: Path, labels: list[str], templates: list[str], device: str, bs: int = 16):
    import open_clip
    cfg = json.loads((clip_dir / "open_clip_config.json").read_text())
    name = "local-" + clip_dir.name
    mc = json.loads(json.dumps(cfg["model_cfg"]))
    if "hf_tokenizer_name" in mc.get("text_cfg", {}):
        mc["text_cfg"]["hf_tokenizer_name"] = str(clip_dir)
    open_clip.factory._MODEL_CONFIGS[name] = mc
    model = open_clip.create_model(name, pretrained=str(clip_dir / "open_clip_model.safetensors"), device="cpu")
    tok = open_clip.get_tokenizer(name)
    del model.visual
    model = model.half().to(device).eval()
    out = []
    with torch.no_grad():
        for i in range(0, len(labels), bs):
            chunk = labels[i:i + bs]
            texts = [t.format(lab) for lab in chunk for t in templates]
            f = model.encode_text(tok(texts).to(device)).float()
            f = nn.functional.normalize(f, dim=-1).view(len(chunk), len(templates), -1).mean(1)
            out.append(nn.functional.normalize(f, dim=-1))
    del model
    torch.cuda.empty_cache()
    return torch.cat(out)


def main(argv=None) -> None:
    import csv
    ap = argparse.ArgumentParser()
    ap.add_argument("--n3d", type=Path, required=True)
    ap.add_argument("--b0", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--uni3d", type=Path, required=True, help="dir with modelzoo/uni3d-<size>/model.pt")
    ap.add_argument("--clip", type=Path, required=True, help="dir with open_clip_config.json + open_clip_model.safetensors (EVA02-E-14-plus)")
    ap.add_argument("--templates", type=Path, required=True, help="Uni3D data/templates.json")
    ap.add_argument("--sizes", default="ti,s,b,l")
    ap.add_argument("--variants", default="", help="comma list of extra checkpoint dirs name:size, e.g. uni3d-b-no-lvis:b")
    ap.add_argument("--orient", default="asis,swapyz")
    ap.add_argument("--split", default="dev")
    ap.add_argument("--srcs", default="gt,sam")
    ap.add_argument("--device", default="cuda")
    a = ap.parse_args(argv)
    ROOT = Path(__file__).resolve().parents[2]
    scenes = (a.b0 / f"scenes_{a.split}.txt").read_text().split()
    v1 = json.loads((a.b0 / "vocab.json").read_text())["table"]
    seen, v2 = set(), []
    for r in csv.DictReader(open(ROOT / "data/fndds/fndds_2019_2020_per100g.csv")):
        d = r["description"].strip().lower()
        if d and d not in seen:
            seen.add(d)
            v2.append(d)
    templates = json.loads(a.templates.read_text())["modelnet40_64"]
    t0 = time.time()
    T1 = text_features(a.clip, v1, templates, a.device)
    T2 = text_features(a.clip, v2, templates, a.device)
    print("text features", T1.shape, T2.shape, round(time.time() - t0, 1), "s", flush=True)
    insts = []
    for src in a.srcs.split(","):
        for s in scenes:
            mp = a.n3d / src / s / "meta.json"
            if not mp.exists():
                continue
            for key, rec in json.loads(mp.read_text())["instances"].items():
                p = a.n3d / src / s / f"pts_{key}.npz"
                if p.exists():
                    insts.append((src, s, key, p))
    print("instances", len(insts), flush=True)
    res: dict = {"_meta": {"sizes": {}, "orient": a.orient}}
    specs = [(f"uni3d-{sz}", sz, f"uni3d-{sz}") for sz in a.sizes.split(",") if sz] + [(v.split(":")[0], v.split(":")[1], v.split(":")[0]) for v in a.variants.split(",") if v]
    for dirname, sz, tag in specs:
        ck = a.uni3d / "modelzoo" / dirname / "model.pt"
        t1 = time.time()
        model, npar = build(sz, ck, a.device)
        res["_meta"]["sizes"][tag] = {"params": npar, "ckpt": str(ck)}
        for orient in a.orient.split(","):
            feats = []
            with torch.no_grad():
                for i in range(0, len(insts), 16):
                    x = torch.from_numpy(np.stack([load_points(p, orient, np.random.default_rng(zlib.crc32(f"{s}|{k}".encode()))) for _, s, k, p in insts[i:i + 16]])).to(a.device)
                    feats.append(nn.functional.normalize(model.encode_pc(x).float(), dim=-1))
            F = torch.cat(feats)
            S1, S2 = F @ T1.T, F @ T2.T
            t1k, t2k = S1.topk(30, dim=1).indices.cpu().numpy(), S2.topk(10, dim=1).indices.cpu().numpy()
            for (src, s, k, _), a1, a2 in zip(insts, t1k, t2k):
                res.setdefault(src, {}).setdefault(s, {}).setdefault(k, {})[f"{tag.replace('uni3d-', '')}_{orient}"] = {"V1": [v1[i] for i in a1], "V2": [v2[i] for i in a2]}
        print(tag, "params", npar, "s", round(time.time() - t1, 1), flush=True)
        del model
        torch.cuda.empty_cache()
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / "retrieval_uni3d.json").write_text(json.dumps(res))
    print("NAME3D_UNI3D_DONE", a.out, round(time.time() - t0, 1), "s", flush=True)


if __name__ == "__main__":
    main()
