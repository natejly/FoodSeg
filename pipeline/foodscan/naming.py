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
    "You are labelling a photo of a meal for a nutrition study. List every distinct food item on the plate "
    "or in the bowl. Give each the MOST SPECIFIC common English name a diner would use: the exact fruit, "
    "vegetable, meat or dish ('kiwi', 'sweet potato', 'grilled chicken breast', 'white rice'), never a "
    "category word such as 'fruit', 'vegetable', 'meat', 'food', 'side', 'snack' or 'produce'. Name whole "
    "items as they are (a whole kiwi is 'kiwi', not 'kiwi slices'). Also give main ingredients and the "
    "container ('plate', 'bowl', 'cup', 'other'). Do not list utensils, the table, drinks, or the container "
    "itself. Do not merge distinct items. Do not explain. "
    "Answer with JSON only: {\"items\": [{\"name\": str, \"ingredients\": [str], \"container\": str}]}"
)
GENERIC = frozenset({"fruit", "fruits", "vegetable", "vegetables", "veggies", "meat", "food", "foods", "produce", "snack",
                     "side", "side dish", "dish", "meal", "item", "starch", "protein", "grain", "dessert", "mixed fruit"})
USAGE = {"input": 0, "output": 0}  # Gemini token totals (output includes thinking tokens), for cost
_ULOCK = threading.Lock()
PROMPTS = {"base": PROMPT, "atomic": PROMPT_ATOMIC, "specific": PROMPT_SPECIFIC}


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
               prompt: str = "base", raw: bool = False, constrained: bool = False, multiview: bool = False):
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
        return _openai(frames, model or "Qwen/Qwen3-VL-8B-Instruct", p, raw, constrained)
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


def _openai(frames, model, prompt=PROMPT, raw=False, constrained=False):
    from openai import OpenAI
    client = OpenAI(base_url=os.environ.get("OPENAI_BASE_URL"), api_key=os.environ.get("OPENAI_API_KEY", "EMPTY"))
    content = [{"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{_jpeg_b64(f)}"}} for f in frames]
    content.append({"type": "text", "text": prompt})
    resp = client.chat.completions.create(
        model=model, messages=[{"role": "user", "content": content}], temperature=0.0,
        response_format={"type": "json_schema", "json_schema": {"name": "foods", "schema": _schema(prompt), "strict": True}}
        if constrained else {"type": "json_object"})
    text = resp.choices[0].message.content
    return text if raw else _parse(text)


def _schema(prompt):
    s = {"type": "string"}
    obj = lambda **kw: {"type": "object", "properties": kw, "required": list(kw), "additionalProperties": False}
    arr = lambda x: {"type": "array", "items": x}
    if PROMPT_ATOMIC in prompt:
        return obj(dish=s, cuisine=s, container=s,
                   items=arr(obj(name=s, prep=s, area_fraction={"type": "number"})),
                   hidden=arr(obj(name=s, reason=s)))
    return obj(items=arr(obj(name=s, ingredients=arr(s), container=s)))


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


def pick_views(scan, n: int = 2) -> list[np.ndarray]:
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
    return [frames[i].rgb() for i in ([i0, i1, i2][:n])]


def name_scan(frames: Sequence[np.ndarray], backend: str = "openai", model: str | None = None, retries: int = 2) -> list[dict]:
    """Specific item names for a scan: 'specific' prompt over all views (one multi-view answer), then, while any
    name is a category word (GENERIC), re-ask with those words named as forbidden. Names still generic after the
    retries are kept (the caller can fall back to --names). Uses the benchmarked offline model (Qwen3-VL-8B via
    vLLM, backend 'openai') unless told otherwise."""
    items = name_foods(frames, backend, model, prompt="specific", constrained=backend == "openai", multiview=len(frames) > 1)
    for _ in range(retries):
        bad = sorted({i["name"] for i in items if i["name"] in GENERIC})
        if not bad:
            break
        extra = ("Your previous answer used the category word(s) " + ", ".join(f"'{b}'" for b in bad) +
                 ", which is not allowed. Look closely at those items and name the exact kind (e.g. kiwi, apple, "
                 "carrot, sweet potato). ")
        PROMPTS["_retry"] = extra + PROMPT_SPECIFIC
        items = name_foods(frames, backend, model, prompt="_retry", constrained=backend == "openai", multiview=len(frames) > 1)
    return items
