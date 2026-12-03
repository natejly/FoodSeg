"""M5 semantic side-information from Qwen3-VL-8B for the learned volume model (docs/VOLUME_MODEL.md section M5).

    python -m eval.volmodel_qwen names  --tables TABLES.pkl --extra-names F.txt... --out names.json      list the unique oracle names (CPU, local)
    python -m eval.volmodel_qwen items  --tables TABLES.pkl --out items.json                            per-item requests (name + scene dir + GT id for the crop)  (CPU, local)
    python -m eval.volmodel_qwen attrs  --requests names.json|items.json --out attrs.jsonl [--crop]     (a) structured attributes via a vLLM OpenAI endpoint  (GPU job, resumable)
    python -m eval.volmodel_qwen embed  --names names.json --out emb.npz [--prompt TEMPLATE]            (b) frozen text embedding of the name (transformers, CPU is enough)
    (the pooled vision-language embedding of the crop (M5 b, second half) is specified in docs/VOLUME_MODEL.md, not implemented)

Everything is cached to disk and resumable.  The attribute prompt asks for SHAPE PRIORS (hollow / porous, rigidity, typical single-piece size, how it sits, expected hidden fraction), not for
volumes, density or calories (the VLM's direct density / kcal numbers were noise in the earlier studies, RESEARCH_HISTORY.md "agentic_food").
Crop: the frame in which the item's GT instance mask is largest, bbox expanded by 25 %.  Oracle names only (no VLM naming errors) as everywhere in this study.
"""
from __future__ import annotations

import argparse
import base64
import io
import json
import os
import pickle
from pathlib import Path

import numpy as np

MODEL = "Qwen/Qwen3-VL-8B-Instruct"
KINDS = ["pile", "pieces", "solid", "leaf", "liquid", "other"]

SCHEMA = {
    "type": "object",
    "properties": {
        "kind": {"type": "string", "enum": KINDS},
        "hollow_or_porous": {"type": "string", "enum": ["no", "partly", "yes"]},
        "rigidity": {"type": "string", "enum": ["rigid", "semi", "deformable"]},
        "piece_length_cm": {"type": "number"}, "piece_width_cm": {"type": "number"}, "piece_height_cm": {"type": "number"},
        "sits": {"type": "string", "enum": ["flat", "mounds", "stacks", "spreads"]},
        "hidden_fraction": {"type": "number"},
        "confidence": {"type": "string", "enum": ["low", "medium", "high"]},
    },
    "required": ["kind", "hollow_or_porous", "rigidity", "piece_length_cm", "piece_width_cm", "piece_height_cm", "sits", "hidden_fraction", "confidence"],
    "additionalProperties": False,
}

PROMPT = """You are helping a 3D food-portion scanner. Item name: "{name}". {crop_line}
Answer ONLY with JSON describing the SHAPE of a typical serving of this item on a plate, as seen from a phone camera scanning around the plate:
- kind: pile (amorphous heap, grains, salad, sauce mound), pieces (separate discrete pieces), solid (one compact solid), leaf (thin leaves / flat sheets), liquid (pourable, pooling), other.
- hollow_or_porous: is the item typically hollow, airy or porous inside (no / partly / yes)?
- rigidity: rigid, semi, or deformable (squashes under its own weight).
- piece_length_cm, piece_width_cm, piece_height_cm: typical size of ONE piece (for piles: typical heap size as served); 0 if not meaningful.
- sits: flat (lies flat), mounds (heaps up), stacks (pieces stack on each other), spreads (spreads out thin).
- hidden_fraction: expected fraction (0 to 1) of the item's volume that is NOT visible from above and the sides when plated (underneath, inside, beneath other items).
- confidence: low, medium, high.
Do not give weight, density, calories or volume."""


def _tables(path):
    T = pickle.load(open(path, "rb"))
    for k, (df, at) in T.items():
        df.attrs.update(at)
    return T


def cmd_names(a):
    T = _tables(a.tables)
    names = set()
    for k, (df, _) in T.items():
        names |= set(df["name"].astype(str))
    for f in a.extra_names or []:
        names |= {x.strip() for x in Path(f).read_text().splitlines() if x.strip()}
    Path(a.out).write_text(json.dumps(sorted(names), indent=0))
    print(len(names), "unique names")


def cmd_items(a):
    T = _tables(a.tables)
    rows = []
    for k, (df, _) in T.items():
        d = df[(df["gate"]) & (df["scored"])]
        for _, r in d.iterrows():
            rows.append({"key": f"{k}|{r['scene']}|{int(r['item_id'])}", "name": str(r["name"]), "set": k, "scene": r["scene"], "item_id": int(r["item_id"])})
    Path(a.out).write_text(json.dumps(rows))
    print(len(rows), "items")


def best_crop(scene_dir: Path, gt_id: int, pad: float = 0.25):
    """JPEG bytes of the crop of the frame where the GT instance gt_id covers the most pixels (gt/masks/<frame>.png holds instance ids), or None."""
    from PIL import Image
    best, bf = 0, None
    for p in sorted((scene_dir / "gt/masks").glob("*.png")):
        m = np.array(Image.open(p))
        n = int((m == gt_id).sum())
        if n > best:
            best, bf = n, p
    if bf is None:
        return None
    m = np.array(Image.open(bf)) == gt_id
    ys, xs = np.nonzero(m)
    img = Image.open(scene_dir / "rgb" / (bf.stem + ".jpg")).convert("RGB")
    sx, sy = img.width / m.shape[1], img.height / m.shape[0]
    x0, x1, y0, y1 = xs.min() * sx, xs.max() * sx, ys.min() * sy, ys.max() * sy
    w, h = x1 - x0, y1 - y0
    box = (max(0, x0 - pad * w), max(0, y0 - pad * h), min(img.width, x1 + pad * w), min(img.height, y1 + pad * h))
    buf = io.BytesIO()
    img.crop(tuple(int(v) for v in box)).save(buf, "JPEG", quality=90)
    return buf.getvalue()


def cmd_attrs(a):
    from openai import OpenAI
    reqs = json.loads(Path(a.requests).read_text())
    reqs = [{"key": r, "name": r} if isinstance(r, str) else r for r in reqs]
    out = Path(a.out)
    done = set()
    if out.exists():
        done = {json.loads(l)["key"] for l in out.read_text().splitlines() if l.strip()}
    client = OpenAI(base_url=os.environ["OPENAI_BASE_URL"], api_key=os.environ.get("OPENAI_API_KEY", "EMPTY"))
    todo = [r for r in reqs if r["key"] not in done]

    def one(r):
        content = []
        crop_line = ""
        if a.crop and r.get("scene_dir"):
            jb = best_crop(Path(r["scene_dir"]), int(r["gt_id"]))
            if jb is not None:
                content.append({"type": "image_url", "image_url": {"url": "data:image/jpeg;base64," + base64.b64encode(jb).decode()}})
                crop_line = "The attached image is the best view of this item."
        content.append({"type": "text", "text": PROMPT.format(name=r["name"], crop_line=crop_line)})
        resp = client.chat.completions.create(model=MODEL, messages=[{"role": "user", "content": content}], temperature=0.0,
                                              response_format={"type": "json_schema", "json_schema": {"name": "attrs", "schema": SCHEMA, "strict": True}})
        return {"key": r["key"], "name": r["name"], "attrs": json.loads(resp.choices[0].message.content), "crop": bool(a.crop and crop_line)}

    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(a.workers) as ex, open(out, "a") as f:
        for res in ex.map(lambda r: _safe(one, r), todo):
            if res:
                f.write(json.dumps(res) + "\n")
                f.flush()
    print("done", len(todo))


def _safe(fn, r):
    try:
        return fn(r)
    except Exception as e:                                           # noqa: BLE001
        print("FAIL", r.get("key"), repr(e)[:200], flush=True)
        return None


def cmd_embed(a):
    """Mean-pooled last-layer hidden state of the Qwen3-VL language tower over the name tokens (text only, no generation)."""
    import torch
    from transformers import AutoModelForImageTextToText, AutoTokenizer
    names = json.loads(Path(a.names).read_text())
    tok = AutoTokenizer.from_pretrained(MODEL)
    model = AutoModelForImageTextToText.from_pretrained(MODEL, dtype=torch.float32)       # bf16 on CPU gave NaN hidden states for 23 of 127 names
    model.eval()
    E = []
    with torch.no_grad():
        for i, n in enumerate(names):
            ids = tok(a.prompt.format(name=n), return_tensors="pt")
            hs = model(**ids, output_hidden_states=True).hidden_states[-1][0].float()
            h = hs[1:] if hs.shape[0] > 1 else hs              # drop the first token (attention-sink outlier)
            v = h.mean(0).numpy()
            if not np.isfinite(v).all():
                print("NONFINITE", n, ids["input_ids"].shape, float(hs.abs().max()), flush=True)
            E.append(v)
            if i % 20 == 0:
                print(i, len(names), flush=True)
    np.savez(a.out, names=np.array(names), emb=np.array(E, np.float32), prompt=a.prompt, model=MODEL)


def main(argv=None):
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    n = sub.add_parser("names")
    n.add_argument("--tables", required=True)
    n.add_argument("--extra-names", nargs="*")
    n.add_argument("--out", required=True)
    i = sub.add_parser("items")
    i.add_argument("--tables", required=True)
    i.add_argument("--out", required=True)
    t = sub.add_parser("attrs")
    t.add_argument("--requests", required=True)
    t.add_argument("--out", required=True)
    t.add_argument("--crop", action="store_true")
    t.add_argument("--workers", type=int, default=32)
    e = sub.add_parser("embed")
    e.add_argument("--names", required=True)
    e.add_argument("--out", required=True)
    e.add_argument("--prompt", default="A photo of {name} served on a plate.")
    a = ap.parse_args(argv)
    {"names": cmd_names, "items": cmd_items, "attrs": cmd_attrs, "embed": cmd_embed}[a.cmd](a)


if __name__ == "__main__":
    main()
