"""FoodScan scene -> SAM 3 LoRA training records (results/sam3_lora/PREREG.md, spec "Prompts").

    recs = scene_to_records(scene_dir, frames)      # one record per (frame, prompt) with >= 1 positive mask
    write_coco(recs, out_dir, split)                # community Sompote/sam3_lora layout: <out>/<split>/_annotations.coco.json

Record: {"image", "scene", "frame", "prompt", "kind": generic|name|container, "masks": [RLE], "hard_neg": [RLE]}.
  generic   "single food item": every food instance of the frame (also those whose name prompt is capped out);
            hard_neg = the container mask (it is a negative for the food prompts only).
  name      one per prompt of `segment.prompt_names(sorted unique names, 12, simplify_names=False)`, the same call the
            benchmark uses; targets = the instances whose simplified name is that prompt.
  container the gt.json container kind ("plate"/"bowl") as its own positive concept.
The table has no mask in the scenes (no `gt/` table label); it enters training only as the community loader's generic
out-of-domain negative "table".
RLE = COCO compressed RLE (pycocotools-compatible, pure numpy so the laptop tests need no pycocotools).
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from PIL import Image

from foodscan import segment

GENERIC = "single food item"
FOOD_MAX = 252                  # instance ids >= 252 are not food (as samprompt_score.FOOD_MAX)


def rle_encode(m: np.ndarray) -> dict:
    """bool HxW -> COCO compressed RLE {"size": [h, w], "counts": str} (column-major runs, maskApi.c string coding)."""
    h, w = m.shape
    flat = np.asarray(m, bool).T.reshape(-1)
    idx = np.flatnonzero(np.diff(flat.astype(np.int8))) + 1
    edges = np.concatenate([[0], idx, [flat.size]])
    runs = np.diff(edges).tolist()
    if flat.size and flat[0]:
        runs = [0] + runs
    out = []
    for i, x in enumerate(runs):
        if i > 2:
            x -= runs[i - 2]
        more = True
        while more:
            c = x & 0x1F
            x >>= 5
            more = (x != -1) if (c & 0x10) else (x != 0)
            out.append(chr((c | 0x20 if more else c) + 48))
    return {"size": [h, w], "counts": "".join(out)}


def rle_decode(r: dict) -> np.ndarray:
    h, w = r["size"]
    s, p, runs = r["counts"], 0, []
    while p < len(s):
        x, k, more = 0, 0, True
        while more:
            c = ord(s[p]) - 48
            x |= (c & 0x1F) << (5 * k)
            more = bool(c & 0x20)
            p += 1
            k += 1
            if not more and (c & 0x10):
                x |= -1 << (5 * k)
        if len(runs) > 2:
            x += runs[-2]
        runs.append(x)
    flat = np.zeros(h * w, bool)
    pos = 0
    for i, n in enumerate(runs):
        if i % 2:
            flat[pos:pos + n] = True
        pos += n
    return flat.reshape(w, h).T


def scene_to_records(scene_dir: Path, frames: list[int], generic: str = GENERIC, cap: int = 12) -> list[dict]:
    sd = Path(scene_dir)
    inst = json.loads((sd / "gt/masks/instances.json").read_text())
    ids = {int(k): v["name"] for k, v in inst.items() if int(k) < FOOD_MAX}
    # sorted unique names = the oracle order of eval.samlift_dump / samprompt_score. The 12-cap never bites on real scenes (max 10 distinct
    # names in train, 8 val/dev, 7 test), so the order only matters for synthetic fixtures.
    prompts = segment.prompt_names(sorted(set(ids.values())), cap, False)
    prompt_of = {i: segment.simplify(n, False) for i, n in ids.items()}
    kind = json.loads((sd / "gt.json").read_text()).get("container", {}).get("kind")
    recs = []
    for f in frames:
        lab = np.array(Image.open(sd / f"gt/masks/{f:06d}.png"))
        cpath = sd / f"gt/container/{f:06d}.png"
        cont = np.array(Image.open(cpath)) == 255 if cpath.exists() else None
        base = {"image": str(sd / f"rgb/{f:06d}.jpg"), "scene": sd.name, "frame": f}
        by_prompt: dict[str, list] = {}
        food = []
        for i in ids:
            m = lab == i
            if not m.any():
                continue
            food.append(rle_encode(m))
            if prompt_of[i] in prompts:
                by_prompt.setdefault(prompt_of[i], []).append(rle_encode(m))
        neg = [rle_encode(cont)] if cont is not None and cont.any() else []
        if food:
            recs.append({**base, "prompt": generic, "kind": "generic", "masks": food, "hard_neg": neg})
        for p in prompts:
            if p in by_prompt:
                recs.append({**base, "prompt": p, "kind": "name", "masks": by_prompt[p], "hard_neg": neg})
        if neg and kind:
            recs.append({**base, "prompt": kind, "kind": "container", "masks": neg, "hard_neg": []})
    return recs


def write_coco(recs: list[dict], out_dir: Path, split: str) -> dict:
    """Records -> <out_dir>/<split>/{_annotations.coco.json, <scene>_<frame>.jpg symlinks}. One category per prompt."""
    import os
    sp = Path(out_dir) / split
    sp.mkdir(parents=True, exist_ok=True)
    cats = {p: i + 1 for i, p in enumerate(sorted({r["prompt"] for r in recs}))}
    imgs, anns = {}, []
    for r in recs:
        key = (r["scene"], r["frame"])
        if key not in imgs:
            fn = f"{r['scene']}_{r['frame']:06d}.jpg"
            link = sp / fn
            if os.path.lexists(link):       # also a dangling link from an earlier run
                os.unlink(link)
            os.symlink(r["image"], link)
            h, w = r["masks"][0]["size"]
            imgs[key] = {"id": len(imgs) + 1, "file_name": fn, "height": h, "width": w}
        for m in r["masks"]:
            mm = rle_decode(m)
            ys, xs = np.where(mm)
            x0, y0 = int(xs.min()), int(ys.min())
            anns.append({"id": len(anns) + 1, "image_id": imgs[key]["id"], "category_id": cats[r["prompt"]],
                         "bbox": [x0, y0, int(xs.max()) - x0 + 1, int(ys.max()) - y0 + 1], "area": int(mm.sum()),
                         "iscrowd": 0, "segmentation": m})
    coco = {"images": list(imgs.values()), "annotations": anns,
            "categories": [{"id": i, "name": p} for p, i in cats.items()]}
    (sp / "_annotations.coco.json").write_text(json.dumps(coco))
    return {"images": len(imgs), "annotations": len(anns), "categories": len(cats)}
