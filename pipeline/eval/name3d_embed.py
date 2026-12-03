"""Arm C: image-text embedding retrieval over the views of a 3D instance (docs/NAME_3D.md section 4).  GPU (or CPU for the small models).

    python -m eval.name3d_embed --b0 BUNDLE_B0 --n3d BUNDLE_N3D --out OUT --emb siglip2_so400m=/path --emb siglip2_b16=/path [--mobileclip NAME=/path/dir] --split dev --srcs gt,sam

For every instance and viewset (c4 = the study's 4 crops, n1 / n3 / n5 = first k of the 3D-chosen views) the L2-normalised image embeddings of the `dim` crops are mean-pooled
and re-normalised, then matched by cosine to the text embeddings of two vocabularies: V1 = the crop-naming table list (vocab.json 'table'), V2 = all FNDDS descriptions.
Template "a photo of {label}, a type of food." (lower case).  Writes OUT/retrieval_<name>.json = {src: {scene: {key: {viewset: {"V1": top-30 labels, "V2": top-10 labels}}}}}.
SigLIP 2 through transformers (safetensors); MobileCLIP2 through open_clip (an isolated install on PYTHONPATH, weights as safetensors).
"""
from __future__ import annotations

import argparse
import csv
import json
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
TEMPLATE = "a photo of {}, a type of food."


def fndds_descriptions() -> list[str]:
    seen, out = set(), []
    for r in csv.DictReader(open(ROOT / "data/fndds/fndds_2019_2020_per100g.csv")):
        d = r["description"].strip().lower()
        if d and d not in seen:
            seen.add(d)
            out.append(d)
    return out


def _tensor(x):
    """transformers 5 may return a model-output object from get_*_features; take its pooled tensor."""
    import torch
    if torch.is_tensor(x):
        return x
    for k in ("pooler_output", "image_embeds", "text_embeds"):
        if getattr(x, k, None) is not None:
            return getattr(x, k)
    return x[0]


class Siglip2:
    def __init__(self, path: str, device: str = "cuda"):
        import torch
        from transformers import AutoModel, AutoProcessor
        self.torch, self.device = torch, device
        self.model = AutoModel.from_pretrained(path, dtype=torch.float16 if device == "cuda" else torch.float32).to(device).eval()
        self.proc = AutoProcessor.from_pretrained(path)
        self.n_params = sum(p.numel() for p in self.model.parameters())

    @property
    def tag(self):
        return "siglip2"

    def images(self, paths: list[Path], bs: int = 32) -> np.ndarray:
        from PIL import Image
        out = []
        with self.torch.no_grad():
            for i in range(0, len(paths), bs):
                ims = [Image.open(p).convert("RGB") for p in paths[i:i + bs]]
                inp = self.proc(images=ims, return_tensors="pt").to(self.device)
                f = _tensor(self.model.get_image_features(pixel_values=inp["pixel_values"].to(self.model.dtype)))
                out.append(self.torch.nn.functional.normalize(f.float(), dim=-1).cpu().numpy())
        return np.concatenate(out)

    def texts(self, texts: list[str], bs: int = 256) -> np.ndarray:
        out = []
        with self.torch.no_grad():
            for i in range(0, len(texts), bs):
                inp = self.proc(text=[t.lower() for t in texts[i:i + bs]], padding="max_length", max_length=64, truncation=True, return_tensors="pt").to(self.device)
                f = _tensor(self.model.get_text_features(input_ids=inp["input_ids"]))
                out.append(self.torch.nn.functional.normalize(f.float(), dim=-1).cpu().numpy())
        return np.concatenate(out)


class OpenClipModel:
    """open_clip model from a local directory (open_clip_config.json + open_clip_model.safetensors)."""

    def __init__(self, path: str, device: str = "cuda"):
        import open_clip
        import torch
        self.torch, self.device = torch, device
        cfg = json.loads((Path(path) / "open_clip_config.json").read_text())
        name = "local-" + Path(path).name
        mc = json.loads(json.dumps(cfg["model_cfg"]))
        if "hf_tokenizer_name" in mc.get("text_cfg", {}):                 # offline: the tokenizer files sit in the model directory
            mc["text_cfg"]["hf_tokenizer_name"] = str(path)
        open_clip.factory._MODEL_CONFIGS[name] = mc
        pc = cfg.get("preprocess_cfg", {})
        kw = {k: pc[k] for k in ("mean", "std") if k in pc}
        self.model, _, self.pre = open_clip.create_model_and_transforms(
            name, pretrained=str(Path(path) / "open_clip_model.safetensors"), device=device,
            **({"image_mean": kw["mean"]} if "mean" in kw else {}), **({"image_std": kw["std"]} if "std" in kw else {}))
        self.model.eval()
        self.tok = open_clip.get_tokenizer(name)
        self.n_params = sum(p.numel() for p in self.model.parameters())

    def images(self, paths, bs: int = 32):
        from PIL import Image
        out = []
        with self.torch.no_grad():
            for i in range(0, len(paths), bs):
                x = self.torch.stack([self.pre(Image.open(p).convert("RGB")) for p in paths[i:i + bs]]).to(self.device)
                f = self.model.encode_image(x)
                out.append(self.torch.nn.functional.normalize(f.float(), dim=-1).cpu().numpy())
        return np.concatenate(out)

    def texts(self, texts, bs: int = 256):
        out = []
        with self.torch.no_grad():
            for i in range(0, len(texts), bs):
                f = self.model.encode_text(self.tok(texts[i:i + bs]).to(self.device))
                out.append(self.torch.nn.functional.normalize(f.float(), dim=-1).cpu().numpy())
        return np.concatenate(out)


def instance_sets(b0: Path, n3d: Path, src: str, scenes: list[str]):
    """{(scene, key): {'c4': [paths], 'n5': [paths], 'geom': dict | None}} (the study's instances)."""
    from eval.name3d_run import load_instances
    inst = load_instances(b0, n3d, src, scenes)
    return {sk: {"c4": r["c4"][0], "n5": r["n5"][0] if r["n5"] else [], "geom": r["geom"]} for sk, r in inst.items()}


def retrieve(model, inst: dict, v1: list[str], v2: list[str], dump: dict | None = None, src: str = ""):
    t1 = model.texts([TEMPLATE.format(x) for x in v1])
    t2 = model.texts([TEMPLATE.format(x) for x in v2])
    paths = sorted({p for r in inst.values() for vs in (r["c4"], r["n5"]) for p in vs}, key=str)
    E = dict(zip(paths, model.images(paths)))
    from eval import name3d_arms as N
    phr = {sk: N.size_phrase(r["geom"]) for sk, r in inst.items()}
    uniq = sorted({v for v in phr.values() if v})
    PE = dict(zip(uniq, model.texts(uniq))) if uniq else {}
    out: dict = {}
    for (s, k), r in inst.items():
        sets = {"c4": r["c4"], "n1": r["n5"][:1], "n3": r["n5"][:3], "n5": r["n5"][:5]}
        d = {}
        if dump is not None:                                       # per-view evidence for the sequential Bayes arm G (docs/NAME_3D.md A4)
            for name in ("c4", "n5"):
                if sets[name]:
                    E_ = np.stack([E[p] for p in sets[name]])
                    dump[f"{src}|{s}|{k}|{name}|sim"] = (E_ @ t1.T).astype(np.float16)
                    dump[f"{src}|{s}|{k}|{name}|emb"] = E_.astype(np.float16)

        def rank(e, name):
            s1, s2 = t1 @ e, t2 @ e
            d[name] = {"V1": [v1[i] for i in np.argsort(-s1)[:30]], "V2": [v2[i] for i in np.argsort(-s2)[:10]], "V1_scores": [float(s1[i]) for i in np.argsort(-s1)[:10]]}

        for name, ps in sets.items():
            if not ps:
                continue
            e = np.mean([E[p] for p in ps], 0)
            e /= np.linalg.norm(e) + 1e-12
            rank(e, name)
            if name == "n5" and phr[(s, k)]:                       # size / shape text on the query side: q = norm(e_img + lambda * e_text(size phrase))
                for lam in N.Q_LAMBDAS:
                    q = e + lam * PE[phr[(s, k)]]
                    rank(q / (np.linalg.norm(q) + 1e-12), f"n5q{lam}")
        out.setdefault(s, {})[k] = d
    return out


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--b0", type=Path, required=True)
    ap.add_argument("--n3d", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--emb", action="append", default=[], help="name=path of a SigLIP 2 model directory (transformers)")
    ap.add_argument("--openclip", action="append", default=[], help="name=path of an open_clip model directory")
    ap.add_argument("--split", default="dev")
    ap.add_argument("--srcs", default="gt,sam")
    ap.add_argument("--device", default="cuda")
    ap.add_argument("--dump-views", action="store_true", help="also write views_<name>.npz: per-view image embeddings and cosine similarities to the V1 labels")
    a = ap.parse_args(argv)
    scenes = (a.b0 / f"scenes_{a.split}.txt").read_text().split()
    v1 = json.loads((a.b0 / "vocab.json").read_text())["table"]
    v2 = fndds_descriptions()
    print("V1", len(v1), "V2", len(v2), flush=True)
    a.out.mkdir(parents=True, exist_ok=True)
    for spec, cls in [(s, Siglip2) for s in a.emb] + [(s, OpenClipModel) for s in a.openclip]:
        name, path = spec.split("=", 1)
        t0 = time.time()
        m = cls(path, a.device)
        res = {"_meta": {"name": name, "path": path, "n_params": m.n_params, "templates": TEMPLATE}}
        dump: dict | None = {} if a.dump_views else None
        for src in a.srcs.split(","):
            inst = instance_sets(a.b0, a.n3d, src, scenes)
            if inst:
                res[src] = retrieve(m, inst, v1, v2, dump, src)
        (a.out / f"retrieval_{name}.json").write_text(json.dumps(res))
        if dump is not None:
            np.savez_compressed(a.out / f"views_{name}.npz", **dump)
        res["_meta"]["seconds"] = round(time.time() - t0, 1)
        print(name, "params", m.n_params, "s", res["_meta"]["seconds"], flush=True)
        del m


if __name__ == "__main__":
    main()
