"""Name the foods on the plate with a VLM, from one or two frames of the scan.

    names = name_foods([frame_a_rgb, frame_b_rgb], backend="gemini")
    # -> [{"name": "white rice", "ingredients": ["rice"], "container": "bowl"}, ...]

Backends
- "gemini": google-genai SDK, model from $NAMING_MODEL (default gemini-3-flash-preview... set it),
  key in $GEMINI_API_KEY. Best food naming in the benchmarks we found (DiningBench 81.8 %).
- "openai": any OpenAI-compatible chat endpoint ($OPENAI_BASE_URL, $OPENAI_API_KEY, $NAMING_MODEL),
  which is how a vLLM-served Qwen3-VL on the cluster is reached.

Design choices from the literature (docs/model_survey.md §5): two views, not more (the
1->2 view gain is where multi-view helps; small models degrade beyond 3); no chain of
thought for naming; strict JSON schema; short plain names that map onto FNDDS.
"""
from __future__ import annotations

import base64
import io
import json
import os
import threading
from functools import lru_cache
from typing import Sequence

import numpy as np
from PIL import Image

PROMPT = (
    "You are labelling a photo of a meal for a nutrition study. List every distinct food item on "
    "the plate or in the bowl. For each item give a short common English name as a diner would say it "
    "(e.g. 'white rice', 'grilled chicken breast', 'steamed broccoli'), its main ingredients, and the "
    "container it sits in ('plate', 'bowl', 'cup', 'other'). Do not list utensils, the table, drinks, "
    "or the container itself as items. Do not merge distinct items. Do not explain. "
    "Answer with JSON only: {\"items\": [{\"name\": str, \"ingredients\": [str], \"container\": str}]}"
)

# Variant B ("atomic"): decomposes composite dishes into single foods and lists likely hidden ingredients.
PROMPT_ATOMIC = (
    "You are labelling a photo of a meal for a nutrition study. Describe the meal and list its food items. "
    "Items must be atomic: one food each, never a composite dish name; a mixed dish (e.g. a burrito bowl, "
    "stir fry, salad) must be decomposed into its visible components. Names are 1-3 words, short and generic "
    "enough to be used as an image-segmentation text prompt (e.g. 'white rice', 'grilled chicken breast', "
    "'broccoli'). For each item give its preparation (cooking method or state) and area_fraction, the rough "
    "share (0-1) of the visible food it covers. Then list 'hidden' ingredients that are likely present but "
    "not visible or hard to see (e.g. 'olive oil', 'butter', 'dressing'), each with the visual cue. "
    "Do not list utensils, the table, drinks, or the container itself as items. Do not explain. "
    "Answer with JSON only: {\"dish\": str, \"cuisine\": str, \"container\": str, "
    "\"items\": [{\"name\": str, \"prep\": str, \"area_fraction\": float}], "
    "\"hidden\": [{\"name\": str, \"reason\": str}]}"
)
# Variant C ("specific"): like base but demands the most specific common name (the SAM 3 prompt and the density /
# USDA lookup both key on it) and forbids category words; used by name_scan().
PROMPT_SPECIFIC = (
    "You are labelling a photo of food for a nutrition study. List every distinct food item visible in the "
    "image. Give each the MOST SPECIFIC common English name a diner would use: the exact fruit, vegetable, "
    "meat or dish ('kiwi', 'sweet potato', 'grilled chicken breast', 'white rice'), never a category word such"
    " as 'fruit', 'vegetable', 'meat', 'food', 'side', 'snack' or 'produce'. Name whole items as they are (a "
    "whole kiwi is 'kiwi', not 'kiwi slices'). Also give main ingredients and the container ('plate', 'bowl', "
    "'cup', 'other'). Do not list utensils, the table or any surface, drinks, or the container itself. Do not "
    "merge distinct items. Do not explain. Answer with JSON only: {\"items\": [{\"name\": str, \"ingredients\": "
    "[str], \"container\": str}]}"
)
EMPTY_HINT = ("Your previous answer listed no items, but the image does contain food: it may be a single item "
              "alone on a table, board or cloth, with no plate or bowl. Look again and name what it is. ")
EMPTY_HINT2 = ("The image does contain food, so never return an empty list. Name the single most prominent food item you "
               "can see; give your best guess if unsure. ")
GENERIC = frozenset({"fruit", "fruits", "vegetable", "vegetables", "veggies", "meat", "food", "foods", "produce", "snack",
                     "side", "side dish", "dish", "meal", "item", "starch", "protein", "grain", "dessert", "mixed fruit"})
USAGE = {"input": 0, "output": 0}  # Gemini token totals (output includes thinking tokens), for cost
_ULOCK = threading.Lock()
PROMPTS = {"base": PROMPT, "atomic": PROMPT_ATOMIC, "specific": PROMPT_SPECIFIC}


_NOT_FOOD = ("baby", "infant", "formula", "beverage", "drink", "juice", "powder", "shake", "smoothie", "coffee", "tea", "beer", "wine",
             "liquor", "cocktail", "soda", "supplement", "water", "milk", "creamer", "syrup", "nfs", "toddler")


@lru_cache(maxsize=None)
def fndds_vocab(data_dir=None) -> list[str]:
    """Food names every one of which maps onto an FNDDS row (so a density and kcal lookup): the first comma segment of each FNDDS
    description, minus drinks / infant foods / category words. Sorted, deduplicated."""
    from pathlib import Path
    import csv
    p = Path(data_dir) if data_dir else Path(__file__).resolve().parents[2] / "data" / "fndds"
    names = set()
    for r in csv.DictReader(open(next(p.glob("fndds_*.csv")))):
        h = r["description"].split(",")[0].strip().lower()
        if h and h not in GENERIC and "(" not in h and not set(h.replace("/", " ").split()) & set(_NOT_FOOD):
            names.add(h)
    return sorted(names)


def _jpeg_b64(rgb: np.ndarray, max_side: int = 1024, quality: int = 90) -> str:
    im = Image.fromarray(rgb)
    im.thumbnail((max_side, max_side))
    buf = io.BytesIO()
    im.save(buf, format="JPEG", quality=quality)
    return base64.b64encode(buf.getvalue()).decode()


def _parse(text: str) -> list[dict]:
    text = text.strip()
    if text.startswith("```"):
        text = text.strip("`")
        text = text[text.find("{"):]
    start, end = text.find("{"), text.rfind("}")
    data = json.loads(text[start:end + 1])
    items = data.get("items", data if isinstance(data, list) else [])
    out = []
    for it in items:
        name = str(it.get("name", "")).strip().lower()
        if name:
            out.append({"name": name,
                        "ingredients": [str(x).lower() for x in it.get("ingredients", [])],
                        "container": str(it.get("container", "plate")).lower()})
    return out


def name_foods(frames: Sequence[np.ndarray], backend: str = "gemini", model: str | None = None,
               prompt: str = "base", raw: bool = False, constrained: bool = False, multiview: bool = False,
               vocab: Sequence[str] | None = None):
    """prompt: key of PROMPTS. raw=True returns the model's text unparsed (the benchmark parses it itself).
    constrained=True (openai backend / vLLM): JSON-schema constrained decoding."""
    model = model or os.environ.get("NAMING_MODEL")
    p = PROMPTS[prompt]
    if multiview:  # frames[0] overhead, rest side views; the prompt (and _schema's lookup) stay keyed on the original text
        note = (f"The {len(frames)} images are different views of the same plate: the first is taken from directly "
                "overhead, the others from the side. Combine them into ONE answer and list each food once.\n\n")
        p = note + p
    if backend == "gemini":
        return _gemini(frames, model or "gemini-3-flash-preview", p, raw)
    if backend == "responses":
        return _responses(frames, model, p, raw)
    if backend == "openai":
        return _openai(frames, model or "Qwen/Qwen3-VL-8B-Instruct", p, raw, constrained, vocab)
    raise ValueError(backend)


def _add_usage(i, o, reasoning=0):
    with _ULOCK:
        USAGE["input"] += i or 0
        USAGE["output"] += o or 0
        USAGE["reasoning"] = USAGE.get("reasoning", 0) + (reasoning or 0)


def _gemini(frames, model, prompt=PROMPT, raw=False):
    from google import genai
    from google.genai import types
    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    parts = [types.Part.from_bytes(data=base64.b64decode(_jpeg_b64(f)), mime_type="image/jpeg") for f in frames]
    parts.append(prompt)
    resp = client.models.generate_content(
        model=model, contents=parts,
        config=types.GenerateContentConfig(
            response_mime_type="application/json", temperature=0.0, max_output_tokens=2000,
            thinking_config=types.ThinkingConfig(thinking_level="minimal")))  # thinking off as far as Gemini 3 allows
    u = resp.usage_metadata
    _add_usage(u.prompt_token_count, (u.candidates_token_count or 0) + (u.thoughts_token_count or 0))
    return resp.text if raw else _parse(resp.text)


def _openai(frames, model, prompt=PROMPT, raw=False, constrained=False, vocab=None):
    from openai import OpenAI
    client = OpenAI(base_url=os.environ.get("OPENAI_BASE_URL"), api_key=os.environ.get("OPENAI_API_KEY", "EMPTY"))
    content = [{"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{_jpeg_b64(f)}"}} for f in frames]
    content.append({"type": "text", "text": prompt})
    resp = client.chat.completions.create(
        model=model, messages=[{"role": "user", "content": content}], temperature=0.0,
        response_format={"type": "json_schema", "json_schema": {"name": "foods", "schema": _schema(prompt, vocab), "strict": True}}
        if constrained else {"type": "json_object"})
    text = resp.choices[0].message.content
    return text if raw else _parse(text)


def _schema(prompt, vocab=None):
    s = {"type": "string"}
    obj = lambda **kw: {"type": "object", "properties": kw, "required": list(kw), "additionalProperties": False}
    arr = lambda x: {"type": "array", "items": x}
    if PROMPT_ATOMIC in prompt:
        return obj(dish=s, cuisine=s, container=s,
                   items=arr(obj(name=s, prep=s, area_fraction={"type": "number"})),
                   hidden=arr(obj(name=s, reason=s)))
    return obj(items=arr(obj(name={"type": "string", "enum": list(vocab)} if vocab else s, ingredients=arr(s), container=s)))


# OpenAI reasoning models via the Responses API (Structured Outputs). effort: luna supports "none" (temperature allowed), sol min is "low".
EFFORT = {"gpt-6-luna": "none", "gpt-6.1-sol": "low"}
_TEMP_OK = [True]   # flips to False if the API rejects temperature=0


def _responses(frames, model, prompt, raw):
    from openai import BadRequestError, OpenAI
    effort = EFFORT.get(model, "low")
    content = [{"type": "input_image", "image_url": f"data:image/jpeg;base64,{_jpeg_b64(f)}", "detail": "high"} for f in frames]
    content.append({"type": "input_text", "text": prompt})
    kw = dict(model=model, input=[{"role": "user", "content": content}], reasoning={"effort": effort}, max_output_tokens=1200,
              text={"format": {"type": "json_schema", "name": "foods", "schema": _schema(prompt), "strict": True}})
    client = OpenAI()
    try:
        resp = client.responses.create(**kw, **({"temperature": 0} if effort == "none" and _TEMP_OK[0] else {}))
    except BadRequestError as e:
        if "temperature" not in str(e):
            raise
        _TEMP_OK[0] = False
        resp = client.responses.create(**kw)
    u = resp.usage
    _add_usage(u.input_tokens, u.output_tokens, u.output_tokens_details.reasoning_tokens)
    return resp.output_text if raw else _parse(resp.output_text)


def pick_frames(scan, n: int = 2) -> list:
    """One near-overhead frame and one oblique frame: the camera whose optical axis is
    most aligned with gravity (ARKit world +Y, i.e. -Y in OpenCV world is 'down') and
    the frame a quarter of the scan later."""
    frames = scan.good_frames()
    if not frames:
        raise RuntimeError("no frames")
    down = np.array([0.0, -1.0, 0.0])                       # ARKit world +Y up -> OpenCV-converted poses keep world axes
    axes = np.array([f.T_cw[:3, 2] for f in frames])       # camera +Z (forward) in world
    i0 = int(np.argmax(axes @ down))
    i1 = (i0 + len(frames) // 4) % len(frames)
    i2 = (i0 + len(frames) // 2) % len(frames)
    return [frames[i] for i in ([i0, i1, i2][:n])]


def pick_views(scan, n: int = 2) -> list[np.ndarray]:
    return [f.rgb() for f in pick_frames(scan, n)]


# --- tight crops around the food (the VLM otherwise sees a ~6 % bbox object in a big frame) ----------------------------
def project_box(frame, pts: np.ndarray, pct: float = 2.0):
    """Pixel bbox (x0, y0, x1, y1) of 3D world points in a frame (percentile-trimmed against stray points), or None."""
    if len(pts) < 20:
        return None
    pc = (frame.T_wc[:3, :3] @ pts.T + frame.T_wc[:3, 3:4])
    pc = pc[:, pc[2] > 0.05]
    if pc.shape[1] < 20:
        return None
    uv = (frame.K_rgb @ pc)[:2] / pc[2]
    x0, y0 = np.percentile(uv, pct, axis=1)
    x1, y1 = np.percentile(uv, 100 - pct, axis=1)
    w, h = frame.rgb_size
    x0, x1, y0, y1 = max(x0, 0), min(x1, w), max(y0, 0), min(y1, h)
    return (x0, y0, x1, y1) if x1 - x0 > 4 and y1 - y0 > 4 else None


def crop_view(rgb: np.ndarray, box, pad: float = 0.25, min_frac: float = 0.2, side: int = 768) -> np.ndarray:
    """Crop `box` with `pad` margin (relative to its long side), at least `min_frac` of the frame wide so a tiny
    object is not blown up into noise, upscaled so the long side is `side` px. box None -> the frame unchanged."""
    if box is None:
        return rgb
    h, w = rgb.shape[:2]
    x0, y0, x1, y1 = box
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    half = max(max(x1 - x0, y1 - y0) * (1 + 2 * pad), min_frac * w) / 2
    a, b, c, d = int(max(cx - half, 0)), int(max(cy - half, 0)), int(min(cx + half, w)), int(min(cy + half, h))
    im = Image.fromarray(rgb[b:d, a:c])
    k = side / max(im.size)
    return np.asarray(im.resize((max(1, round(im.width * k)), max(1, round(im.height * k))), Image.BICUBIC))


def food_crops(frames: Sequence, pts_above: np.ndarray, **kw) -> list[np.ndarray]:
    """Crops of Frame objects around the above-plane points (3D footprint of the food); no points -> full frames."""
    return [crop_view(f.rgb(), project_box(f, pts_above), **kw) for f in frames]


# --- multi-view vote ----------------------------------------------------------------------------------------------------
def _norm(name: str) -> str:
    return " ".join(w[:-1] if w.endswith("s") and not w.endswith("ss") else w for w in name.lower().split())


def vote_items(answers: Sequence[list[dict]], min_frac: float = 0.5) -> list[dict]:
    """Majority over per-view answers (the first answer wins ties: pass the joint multi-view answer first). An item name
    is kept when at least `min_frac` of the answers list it; none reaching that -> the single most voted name.
    Each kept item carries 'votes' (share of answers naming it) as its confidence."""
    answers = [a for a in answers if a]
    if not answers:
        return []
    count, first = {}, {}
    for ans in answers:
        for k in {_norm(i["name"]) for i in ans}:
            count[k] = count.get(k, 0) + 1
        for i in ans:
            first.setdefault(_norm(i["name"]), i)
    keep = [k for k, c in count.items() if c >= min_frac * len(answers)] or [max(count, key=count.get)]
    keep.sort(key=lambda k: -count[k])   # stable: ties keep first-seen order
    return [{**first[k], "votes": count[k] / len(answers)} for k in keep]


class NamingFailed(RuntimeError):
    """The VLM gave no specific food name (or could not be reached); the main path stops before SAM 3."""


def specific_names(names) -> list[str]:
    return [n for n in names if n and n not in GENERIC]


def name_scan(frames: Sequence[np.ndarray], backend: str = "openai", model: str | None = None, retries: int = 2,
              vote: bool = False, constrain: bool = False, empty_retry: bool = True) -> list[dict]:
    """Specific item names for a scan: 'specific' prompt over all views (one multi-view answer), then, while any
    name is a category word (GENERIC), re-ask with those words named as forbidden. Names still generic after the
    retries are kept (the caller can fall back to --names). Uses the benchmarked offline model (Qwen3-VL-8B via
    vLLM, backend 'openai') unless told otherwise."""
    def _ask(*a, **kw):   # unparseable / runaway JSON from the VLM counts as an empty answer (and is retried)
        try:
            return name_foods(*a, **kw)
        except ValueError:   # json.JSONDecodeError
            return []
    vocab = fndds_vocab() if constrain and backend == "openai" else None   # names restricted to FNDDS-mappable ones (constrained decoding)
    if vote and len(frames) > 1:   # joint answer + one answer per view; majority over them (joint first: wins ties)
        ans = [name_scan(frames, backend, model, retries, constrain=constrain)] + [name_scan([f], backend, model, retries, constrain=constrain) for f in frames]
        return vote_items(ans)
    items = _ask(frames, backend, model, prompt="specific", constrained=backend == "openai", multiview=len(frames) > 1, vocab=vocab)
    for _ in range(retries):
        bad = sorted({i["name"] for i in items if i["name"] in GENERIC})
        if not bad:
            break
        extra = ("Your previous answer used the category word(s) " + ", ".join(f"'{b}'" for b in bad) +
                 ", which is not allowed. Look closely at those items and name the exact kind (e.g. kiwi, apple, "
                 "carrot, sweet potato). ")
        rk = f"_retry{threading.get_ident()}"   # per thread: callers run name_scan concurrently
        PROMPTS[rk] = extra + PROMPT_SPECIFIC
        items = _ask(frames, backend, model, prompt=rk, constrained=backend == "openai", multiview=len(frames) > 1, vocab=vocab)
    if not items and empty_retry:   # empty list (the VLM saw no plate): re-ask with a hint, then a stronger one; all views, then the first alone
        for hint in (EMPTY_HINT, EMPTY_HINT2):
            PROMPTS["_empty"] = hint + PROMPT_SPECIFIC   # constant text: safe to share between threads
            for fr in ([frames, frames[:1]] if len(frames) > 1 else [frames]):
                items = _ask(fr, backend, model, prompt="_empty", constrained=backend == "openai", multiview=len(fr) > 1, vocab=vocab)
                if items:
                    break
            if items:
                break
    return items   # [] only if every retry was empty: run_meal then prompts SAM 3 with "food" (item named "food")
