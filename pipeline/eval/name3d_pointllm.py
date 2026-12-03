"""Arm D3: PointLLM 7B v1.2 (point-cloud LLM) asked what food an instance's coloured point cloud is (docs/NAME_3D.md).  GPU, ~16 GB.

    python -m eval.name3d_pointllm --n3d BUNDLE_N3D --b0 BUNDLE_B0 --out OUT --model DIR --split dev --srcs gt,sam --orient asis,swapyz [--limit N]

PointLLM (Xu et al., ECCV 2024; weights `RunsenXu/PointLLM_7B_v1.2`, licence CC BY-NC-SA 4.0 = research use) is a LLaMA-7B whose input embeddings carry 513 projected tokens of a PointBERT
encoding of an 8192-point xyz+rgb cloud.  The repository (https://github.com/OpenRobotLab/PointLLM, now Sage-PhysicalAI/PointLLM) pins transformers 4.28.0.dev; its model classes are NOT
used.  Everything needed was READ (pointllm/model/pointllm.py, pointbert/point_encoder.py, dvae.py, misc.py, conversation.py, eval/PointLLM_chat.py) and is re-implemented here against the
current transformers: the PointBERT backbone and the 3-layer projection are rebuilt with the checkpoint's key names, the LLM is a stock `LlamaForCausalLM`, the point tokens
(<point_start> + 513 x <point_patch> + <point_end>) are spliced into the input embeddings exactly as `PointLLMLlamaModel.forward` does, and the prompt follows the `vicuna_v1_1`
template.  Weights: the three `.bin` shards (pickles) are read with `torch.load(weights_only=True)`.
Point cloud: 8192 points sampled from the fused item points, xyz centred and scaled into the unit sphere (data/utils.py pc_norm), rgb in [0, 1]; orientation 'asis' (world Y up) or
'swapyz' (as for Uni3D; PointLLM's Objaverse clouds are not documented as y- or z-up).  Greedy decoding (the repository's chat script samples; temperature 0 is used here like everywhere
in this study), 40 new tokens.  Two prompts: P1 = "What is this?" (the model's own classification prompt), P2 = a food-aware prompt.
Output OUT/<split>/names.json = {src: {"D.pointllm.<P>.<orient>": {scene: {key: name}}}} (name = the cleaned answer) and OUT/<split>/answers.json (raw answers).
"""
from __future__ import annotations

import argparse
import json
import re
import time
import zlib
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn

NPOINTS = 8192
SYSTEM = "A chat between a curious user and an artificial intelligence assistant. The assistant gives helpful, detailed, and polite answers to the user's questions."
PROMPTS = {"P1": "What is this?",
           "P2": "This 3D point cloud is a single food item on a plate. What food is it? Answer with the most specific common English name only."}
START, PATCH, END = "<point_start>", "<point_patch>", "<point_end>"


def fps(xyz: torch.Tensor, n: int, gen: torch.Generator | None = None) -> torch.Tensor:
    """Farthest point sampling -> centre coordinates B x n x 3 (random first point like pointllm.model.pointbert.misc.fps, here from a seeded generator)."""
    B, N, _ = xyz.shape
    cent = torch.zeros(B, n, dtype=torch.long, device=xyz.device)
    dist = torch.full((B, N), 1e10, device=xyz.device)
    far = torch.randint(0, N, (B,), generator=gen, device="cpu").to(xyz.device)
    ar = torch.arange(B, device=xyz.device)
    for i in range(n):
        cent[:, i] = far
        c = xyz[ar, far].unsqueeze(1)
        dist = torch.minimum(dist, ((xyz - c) ** 2).sum(-1))
        far = dist.argmax(-1)
    return torch.gather(xyz, 1, cent.unsqueeze(-1).expand(-1, -1, 3))


def knn_point(k: int, xyz: torch.Tensor, new_xyz: torch.Tensor) -> torch.Tensor:
    d = -2 * new_xyz @ xyz.transpose(1, 2) + (new_xyz ** 2).sum(-1, keepdim=True) + (xyz ** 2).sum(-1).unsqueeze(1)
    return torch.topk(d, k, dim=-1, largest=False, sorted=False).indices


class Group(nn.Module):
    def __init__(self, num_group: int, group_size: int):
        super().__init__()
        self.num_group, self.group_size = num_group, group_size

    def forward(self, data: torch.Tensor, gen=None):
        B, N, C = data.shape
        xyz, rgb = data[:, :, :3], data[:, :, 3:]
        center = fps(xyz, self.num_group, gen)
        idx = knn_point(self.group_size, xyz, center)
        flat = (idx + torch.arange(B, device=xyz.device).view(-1, 1, 1) * N).view(-1)
        nx = xyz.reshape(B * N, -1)[flat].view(B, self.num_group, self.group_size, 3) - center.unsqueeze(2)
        nr = rgb.reshape(B * N, -1)[flat].view(B, self.num_group, self.group_size, -1)
        return torch.cat((nx, nr), dim=-1), center


class Encoder(nn.Module):
    def __init__(self, encoder_channel: int, point_input_dims: int):
        super().__init__()
        self.encoder_channel = encoder_channel
        self.first_conv = nn.Sequential(nn.Conv1d(point_input_dims, 128, 1), nn.BatchNorm1d(128), nn.ReLU(inplace=True), nn.Conv1d(128, 256, 1))
        self.second_conv = nn.Sequential(nn.Conv1d(512, 512, 1), nn.BatchNorm1d(512), nn.ReLU(inplace=True), nn.Conv1d(512, encoder_channel, 1))

    def forward(self, pg: torch.Tensor):
        bs, g, n, c = pg.shape
        f = self.first_conv(pg.reshape(bs * g, n, c).transpose(2, 1))
        fg = torch.max(f, dim=2, keepdim=True)[0]
        f = self.second_conv(torch.cat([fg.expand(-1, -1, n), f], dim=1))
        return torch.max(f, dim=2, keepdim=False)[0].reshape(bs, g, self.encoder_channel)


class Mlp(nn.Module):
    def __init__(self, d: int, hidden: int):
        super().__init__()
        self.fc1, self.act, self.fc2 = nn.Linear(d, hidden), nn.GELU(), nn.Linear(hidden, d)

    def forward(self, x):
        return self.fc2(self.act(self.fc1(x)))


class Attention(nn.Module):
    def __init__(self, dim: int, heads: int):
        super().__init__()
        self.heads, self.scale = heads, (dim // heads) ** -0.5
        self.qkv, self.proj = nn.Linear(dim, dim * 3, bias=False), nn.Linear(dim, dim)

    def forward(self, x):
        B, N, C = x.shape
        q, k, v = self.qkv(x).reshape(B, N, 3, self.heads, C // self.heads).permute(2, 0, 3, 1, 4)
        a = ((q @ k.transpose(-2, -1)) * self.scale).softmax(dim=-1)
        return self.proj((a @ v).transpose(1, 2).reshape(B, N, C))


class Block(nn.Module):
    def __init__(self, dim: int, heads: int):
        super().__init__()
        self.norm1, self.norm2 = nn.LayerNorm(dim), nn.LayerNorm(dim)
        self.attn, self.mlp = Attention(dim, heads), Mlp(dim, int(dim * 4.0))

    def forward(self, x):
        x = x + self.attn(self.norm1(x))
        return x + self.mlp(self.norm2(x))


class TransformerEncoder(nn.Module):
    def __init__(self, dim: int, depth: int, heads: int):
        super().__init__()
        self.blocks = nn.ModuleList([Block(dim, heads) for _ in range(depth)])

    def forward(self, x, pos):
        for b in self.blocks:
            x = b(x + pos)
        return x


class PointTransformer(nn.Module):
    """PointBERT backbone of PointLLM v1.2 (config PointTransformer_8192point_2layer.yaml: dim 384, depth 12, 6 heads, 512 groups of 32, point_dims 6, no max-pool)."""

    def __init__(self, trans_dim=384, depth=12, heads=6, group_size=32, num_group=512, encoder_dims=256, point_dims=6):
        super().__init__()
        self.group_divider = Group(num_group, group_size)
        self.encoder = Encoder(encoder_dims, point_dims)
        self.reduce_dim = nn.Linear(encoder_dims, trans_dim)
        self.cls_token = nn.Parameter(torch.zeros(1, 1, trans_dim))
        self.cls_pos = nn.Parameter(torch.randn(1, 1, trans_dim))
        self.pos_embed = nn.Sequential(nn.Linear(3, 128), nn.GELU(), nn.Linear(128, trans_dim))
        self.blocks = TransformerEncoder(trans_dim, depth, heads)
        self.norm = nn.LayerNorm(trans_dim)

    def forward(self, pts: torch.Tensor, gen=None):
        nb, center = self.group_divider(pts, gen)
        tok = self.reduce_dim(self.encoder(nb))
        x = torch.cat((self.cls_token.expand(tok.size(0), -1, -1), tok), dim=1)
        pos = torch.cat((self.cls_pos.expand(tok.size(0), -1, -1), self.pos_embed(center)), dim=1)
        return self.norm(self.blocks(x, pos))                           # B, 513, 384


class PointParts(nn.Module):
    """Holds the point modules under the checkpoint's key names (after the leading 'model.')."""

    def __init__(self, hidden: int = 4096):
        super().__init__()
        self.point_backbone = PointTransformer()
        self.point_proj = nn.Sequential(nn.Linear(384, 1024), nn.GELU(), nn.Linear(1024, 2048), nn.GELU(), nn.Linear(2048, hidden))


def load_point_cloud(path: Path, orient: str, seed: int) -> np.ndarray:
    z = np.load(path)
    xyz, rgb = z["xyz"].astype(np.float64), z["rgb"].astype(np.float32) / 255.0
    sel = np.random.default_rng(seed).choice(len(xyz), NPOINTS, replace=len(xyz) < NPOINTS)
    xyz, rgb = xyz[sel], rgb[sel]
    if orient == "swapyz":
        xyz[:, [1, 2]] = xyz[:, [2, 1]]
    xyz = xyz - xyz.mean(0)
    m = np.linalg.norm(xyz, axis=1).max()
    xyz = xyz / m if m > 1e-6 else np.zeros_like(xyz)
    return np.concatenate([xyz, rgb], 1).astype(np.float32)


def prompt_for(question: str, n_patch: int = 513) -> str:
    """vicuna_v1_1 (SeparatorStyle.TWO, sep ' ', sep2 '</s>'): system + ' USER: ' + message + ' ASSISTANT:'; the first message starts with the point tokens."""
    msg = START + PATCH * n_patch + END + "\n" + question
    return SYSTEM + " " + "USER: " + msg + " " + "ASSISTANT:"


def clean_answer(text: str) -> str:
    """Free-text answer -> a food name: lower case, first sentence / clause, leading 'this is (a|an|the)' removed, at most 5 words."""
    t = text.strip().lower().replace("</s>", " ")
    t = re.split(r"[.\n!?;]", t)[0]
    t = re.sub(r"^(this|it|that) (is|looks like|appears to be|seems to be)( an?| the| some)?\s+", "", t)
    t = re.sub(r"^(an?|the|some)\s+", "", t)
    t = re.split(r",| with | on | that | which | in | of the ", t)[0]
    return " ".join(t.split()[:5]).strip()


def load_model(model_dir: Path, device: str, dtype=torch.float16):
    from transformers import AutoTokenizer, LlamaConfig, LlamaForCausalLM
    cfg = json.loads((model_dir / "config.json").read_text())
    lc = LlamaConfig(hidden_size=cfg["hidden_size"], intermediate_size=cfg["intermediate_size"], num_hidden_layers=cfg["num_hidden_layers"],
                     num_attention_heads=cfg["num_attention_heads"], vocab_size=cfg["vocab_size"], rms_norm_eps=cfg["rms_norm_eps"],
                     max_position_embeddings=cfg["max_position_embeddings"], pad_token_id=cfg["pad_token_id"], bos_token_id=1, eos_token_id=2, tie_word_embeddings=False)
    torch.set_default_dtype(dtype)
    llm = LlamaForCausalLM(lc)
    torch.set_default_dtype(torch.float32)
    parts = PointParts(cfg["hidden_size"])
    idx = json.loads((model_dir / "pytorch_model.bin.index.json").read_text())["weight_map"]
    llm_sd, pt_sd = {}, {}
    for shard in sorted(set(idx.values())):
        sd = torch.load(model_dir / shard, map_location="cpu", weights_only=True)
        for k, v in sd.items():
            if k.startswith("model.point_backbone.") or k.startswith("model.point_proj."):
                pt_sd[k[len("model."):]] = v.float()
            else:
                llm_sd[k] = v.to(dtype)
        del sd
    r = llm.load_state_dict(llm_sd, strict=False)
    bad = [k for k in r.missing_keys if "rotary" not in k] + [k for k in r.unexpected_keys if "rotary_emb" not in k]
    if bad:
        raise RuntimeError(f"LLM state dict mismatch: {bad[:6]} ({len(bad)})")
    r2 = parts.load_state_dict(pt_sd, strict=False)
    if r2.missing_keys or r2.unexpected_keys:
        raise RuntimeError(f"point module state dict mismatch: missing {r2.missing_keys[:6]} unexpected {r2.unexpected_keys[:6]}")
    tok = AutoTokenizer.from_pretrained(str(model_dir))
    tok.add_tokens([PATCH], special_tokens=True)
    tok.add_tokens([START, END], special_tokens=True)
    ids = tok.convert_tokens_to_ids([PATCH, START, END])
    if ids != [32000, 32001, 32002]:
        raise RuntimeError(f"point token ids {ids} differ from the checkpoint's embedding layout [32000, 32001, 32002]")
    return llm.to(device).eval(), parts.to(device).eval(), tok, ids, sum(p.numel() for p in llm.parameters()) + sum(p.numel() for p in parts.parameters())


@torch.no_grad()
def answer(llm, parts, tok, ids, pc: np.ndarray, question: str, device: str, seed: int, max_new: int = 40) -> str:
    patch, start, end = ids
    x = torch.from_numpy(pc).unsqueeze(0).to(device)
    gen = torch.Generator().manual_seed(seed)
    feats = parts.point_proj(parts.point_backbone(x, gen)).to(llm.dtype)[0]                   # 513 x hidden
    input_ids = tok([prompt_for(question)], return_tensors="pt").input_ids.to(device)
    emb = llm.get_input_embeddings()(input_ids)[0]
    s = int((input_ids[0] == start).nonzero()[0])
    assert int(input_ids[0, s + feats.shape[0] + 1]) == end and (input_ids[0, s + 1:s + 1 + feats.shape[0]] == patch).all()
    emb = torch.cat([emb[:s + 1], feats, emb[s + feats.shape[0] + 1:]], dim=0).unsqueeze(0)
    out = llm.generate(inputs_embeds=emb, attention_mask=torch.ones(emb.shape[:2], dtype=torch.long, device=device), do_sample=False, max_new_tokens=max_new,
                       eos_token_id=2, pad_token_id=0)
    return tok.batch_decode(out, skip_special_tokens=True)[0].strip()


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--n3d", type=Path, required=True)
    ap.add_argument("--b0", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--model", type=Path, required=True)
    ap.add_argument("--split", default="dev")
    ap.add_argument("--srcs", default="gt,sam")
    ap.add_argument("--orient", default="asis,swapyz")
    ap.add_argument("--prompts", default="P1,P2")
    ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--device", default="cuda")
    ap.add_argument("--dtype", default="fp16", choices=["fp16", "bf16", "fp32"])
    ap.add_argument("--max-new", type=int, default=40)
    a = ap.parse_args(argv)
    scenes = (a.b0 / f"scenes_{a.split}.txt").read_text().split()[: a.limit]
    t0 = time.time()
    llm, parts, tok, ids, npar = load_model(a.model, a.device, {"fp16": torch.float16, "bf16": torch.bfloat16, "fp32": torch.float32}[a.dtype])
    print("loaded", npar, "params", round(time.time() - t0, 1), "s", flush=True)
    od = a.out / a.split
    od.mkdir(parents=True, exist_ok=True)
    names: dict = {}
    raw: dict = {}
    n = 0
    for src in a.srcs.split(","):
        for s in scenes:
            mp = a.n3d / src / s / "meta.json"
            if not mp.exists():
                continue
            for key in json.loads(mp.read_text())["instances"]:
                p = a.n3d / src / s / f"pts_{key}.npz"
                if not p.exists():
                    continue
                for orient in a.orient.split(","):
                    seed = zlib.crc32(f"{s}|{key}".encode())
                    pc = load_point_cloud(p, orient, seed)
                    for pr in a.prompts.split(","):
                        txt = answer(llm, parts, tok, ids, pc, PROMPTS[pr], a.device, seed, a.max_new)
                        arm = f"D.pointllm.{pr}.{orient}"
                        names.setdefault(src, {}).setdefault(arm, {}).setdefault(s, {})[key] = clean_answer(txt)
                        raw.setdefault(src, {}).setdefault(arm, {}).setdefault(s, {})[key] = txt
                n += 1
                if n % 20 == 0:
                    print(n, "instances", round(time.time() - t0, 1), "s", flush=True)
    (od / "names.json").write_text(json.dumps(names))
    (od / "answers.json").write_text(json.dumps(raw))
    (od / "usage.json").write_text(json.dumps({"params": npar, "seconds": round(time.time() - t0, 1), "instances": n, "prompts": PROMPTS}))
    print("NAME3D_POINTLLM_DONE", od, round(time.time() - t0, 1), "s", flush=True)


if __name__ == "__main__":
    main()
