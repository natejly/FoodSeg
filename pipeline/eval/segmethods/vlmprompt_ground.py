"""Track A step 1: Qwen3-VL (vLLM OpenAI server) grounds every oracle item instance in every frame.

    python -m eval.segmethods.vlmprompt_ground --list LIST --manifest MANIFEST --out OUT [--model Qwen/Qwen3-VL-8B-Instruct] [--workers 16]

Input per scene: the rgb frames (resized to image side 1008 as the SAM 3 dump) + the ORACLE item names with per-name counts (manifest items[].name).
Output OUT/<scene>.ground.json:
  {"model","prompt_version","frames": {"<stem>": {"hw":[H,W], "raw": str, "items":[{"label","box":[x0,y0,x1,y1] normalised 0..1,"point":[x,y] normalised 0..1 | null}]}}}
Coordinate convention: Qwen3-VL emits coordinates relative to a 0..1000 grid (not absolute pixels like Qwen2.5-VL); the prompt states this and
`convention` ("rel1000" default | "abs") can be switched at parse time (eval: vlmprompt_eval). No GT other than oracle names/counts is used.
Needs OPENAI_BASE_URL (+ OPENAI_API_KEY=EMPTY) pointing at a running `vllm serve`.
"""
from __future__ import annotations

import argparse
import base64
import io
import json
import re
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

PROMPT_VERSION = "v1"
IMAGE_SIDE = 1008


def build_prompt(counts: dict[str, int]) -> str:
    lst = ", ".join(f"{n} x {name}" for name, n in counts.items())
    total = sum(counts.values())
    return (
        "This image shows food on a plate or bowl on a table. The food consists of exactly these items (count x name): "
        f"{lst}. That is {total} separate food items in total (the plate/bowl itself is not an item).\n"
        "Locate EVERY individual item, including each copy of a repeated item, as one entry per physical item. Items may touch or overlap; "
        "give each its own tight box around only that single item and one point on the item's centre. Items that are partly hidden still get an entry for the visible part. "
        "If an item is completely invisible in this view, omit it.\n"
        "Answer with JSON only, a list of objects like "
        '[{"label": "<name exactly as given>", "bbox_2d": [x1, y1, x2, y2], "point_2d": [x, y]}] '
        "with coordinates relative to the image on a 0-1000 grid."
    )


def parse_items(raw: str, labels: list[str], convention: str = "rel1000", hw: tuple[int, int] | None = None) -> list[dict]:
    """Parse the model answer into items with normalised (0..1) xyxy boxes / points. Tolerates ```json fences and truncated lists."""
    txt = raw.strip()
    m = re.search(r"```(?:json)?\s*(.*?)```", txt, re.S)
    if m:
        txt = m.group(1)
    objs = []
    try:
        a, b = txt.index("["), txt.rindex("]")
        v = json.loads(txt[a:b + 1])
        objs = [o for o in v if isinstance(o, dict)]
    except (ValueError, json.JSONDecodeError):
        for ob in re.findall(r"\{[^{}]*\}", txt):
            try:
                objs.append(json.loads(ob))
            except json.JSONDecodeError:
                pass
    out = []
    for o in objs:
        lab = o.get("label") or o.get("name")
        bb = o.get("bbox_2d") or o.get("bbox") or o.get("box")
        pt = o.get("point_2d") or o.get("point")
        if lab is None:
            continue
        try:
            lab = str(lab)
            box = None if bb is None else [float(x) for x in bb][:4]
            point = None if pt is None else [float(x) for x in pt][:2]
        except (TypeError, ValueError):
            continue
        if convention == "rel1000":
            sx = sy = 1000.0
        elif convention == "abs":
            if hw is None:
                raise ValueError("abs convention needs hw")
            sx, sy = float(hw[1]), float(hw[0])
        else:
            raise ValueError(convention)
        if box is not None and len(box) == 4:
            box = [min(max(box[0] / sx, 0.0), 1.0), min(max(box[1] / sy, 0.0), 1.0), min(max(box[2] / sx, 0.0), 1.0), min(max(box[3] / sy, 0.0), 1.0)]
            if box[2] <= box[0] or box[3] <= box[1]:
                box = None
        else:
            box = None
        if point is not None and len(point) == 2:
            point = [min(max(point[0] / sx, 0.0), 1.0), min(max(point[1] / sy, 0.0), 1.0)]
        else:
            point = None
        if box is None and point is None:
            continue
        out.append({"label": lab, "box": box, "point": point})
    return out


def snap_label(lab: str, labels: list[str]) -> str:
    """Map the model's label onto one of the oracle names (exact, case-insensitive, then containment); unknown labels are kept as is."""
    l = lab.strip().lower()
    for n in labels:
        if n.lower() == l:
            return n
    for n in labels:
        if n.lower() in l or l in n.lower():
            return n
    return lab


def _jpeg_b64(img) -> str:
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=92)
    return base64.b64encode(buf.getvalue()).decode()


def ground_frame(client, model: str, img, counts: dict[str, int], max_tokens: int = 1500) -> dict:
    labels = list(counts)
    r = client.chat.completions.create(
        model=model, temperature=0.0, max_tokens=max_tokens,
        messages=[{"role": "user", "content": [
            {"type": "image_url", "image_url": {"url": "data:image/jpeg;base64," + _jpeg_b64(img)}},
            {"type": "text", "text": build_prompt(counts)}]}])
    raw = r.choices[0].message.content or ""
    items = parse_items(raw, labels)
    for it in items:
        it["label"] = snap_label(it["label"], labels)
    return {"hw": [img.height, img.width], "raw": raw, "items": items}


def load_frame_image(path: Path):
    from PIL import Image
    img = Image.open(path).convert("RGB")
    sc = IMAGE_SIDE / max(img.size)
    if sc < 1:
        img = img.resize((round(img.width * sc), round(img.height * sc)), Image.BILINEAR)
    return img


def scene_counts(manifest: dict, scene: str) -> dict[str, int]:
    c = Counter(it["name"] for it in manifest["scenes"][scene]["items"])
    return dict(sorted(c.items()))


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--list", type=Path, required=True)
    ap.add_argument("--manifest", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--model", default="Qwen/Qwen3-VL-8B-Instruct")
    ap.add_argument("--workers", type=int, default=16)
    a = ap.parse_args(argv)
    from openai import OpenAI
    client = OpenAI()
    man = json.loads(a.manifest.read_text())
    a.out.mkdir(parents=True, exist_ok=True)
    scenes = [Path(ln.split("\t")[1]) for ln in a.list.read_text().splitlines() if ln.strip()]
    for sd in scenes:
        f = a.out / f"{sd.name}.ground.json"
        if f.exists() or sd.name not in man["scenes"]:
            continue
        counts = scene_counts(man, sd.name)
        files = sorted((sd / "rgb").glob("*.jpg"), key=lambda p: int(p.stem))
        with ThreadPoolExecutor(a.workers) as ex:
            res = list(ex.map(lambda p: ground_frame(client, a.model, load_frame_image(p), counts), files))
        out = {"model": a.model, "prompt_version": PROMPT_VERSION, "counts": counts,
               "frames": {str(int(p.stem)): r for p, r in zip(files, res)}}
        tmp = f.with_suffix(".tmp")
        tmp.write_text(json.dumps(out))
        tmp.replace(f)
        n = [len(r["items"]) for r in res]
        print(sd.name, "frames", len(files), "items/frame mean", sum(n) / max(len(n), 1), "expected", sum(counts.values()), flush=True)


if __name__ == "__main__":
    main()
