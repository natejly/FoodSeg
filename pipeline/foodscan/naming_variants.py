"""Plated-scene naming variants (results/user_hints/NAMING_IMPROVE_PREREG.md). Opt-in; the main path uses naming.name_scan unless
SETTINGS["naming_variant"] says otherwise.

    name_variant(crops, "dish") -> {"items": [{"name", "votes", ...}], "alts": {name: [alt, ...]}, "calls": int}

crops = the 3 food-footprint crops (RGB arrays) of the scan, as naming.food_crops returns them. Variants:
  base   current production naming: joint answer + one per view, majority vote (== naming.name_scan(crops, vote=True))
  dish   same structure, prompt asks for the specific dish incl. toppings / sauces / preparation (no dataset labels as examples)
  sv     base answers + 8 sampled joint answers (T 0.7), majority over all 12
  desc   one 'look' field (what is visible) before each 'name', joint + per view + vote
  top3   each item carries its 2 next most likely names (kept in "alts"); top-1 is the item name; joint + per view + vote
  gcrop  VLM boxes the items on the overhead crop, each box is cropped and named alone (per-item crop naming)
"""
from __future__ import annotations

import json

from foodscan import naming
from foodscan.naming import PROMPT_SPECIFIC, _norm, vote_items
from foodscan.naming_signals import MODEL, NOTE, _client, _user

VARIANTS = ("base", "dish", "sv", "desc", "top3", "gcrop")
NSAMP, TEMP = 8, 0.7

PROMPT_DISH = (
    "You are labelling a photo of food for a nutrition study. List every distinct food item or dish visible in the image. "
    "Give each the most specific name a diner or a menu would use for what is actually served: include visible toppings, "
    "sauces, fillings and the preparation when they change what the food is (for example 'pancakes with maple syrup', "
    "'pasta with tomato sauce', 'tomato soup', 'grilled salmon fillet'), not a bare ingredient and never a generic word such "
    "as 'bread', 'sauce', 'meat', 'vegetable' or 'food'. Name sauces, dips, stews, porridges and mashed or pureed foods by what "
    "they are, not by the plate they sit on. Name whole pieces as they are. Also give main ingredients and the container "
    "('plate', 'bowl', 'cup', 'other'). Do not list utensils, the table or any surface, drinks, or the container itself. "
    "Do not merge distinct items. Do not explain. Answer with JSON only: {\"items\": [{\"name\": str, \"ingredients\": "
    "[str], \"container\": str}]}")
PROMPT_DESC = (
    "You are labelling a photo of food for a nutrition study. For every distinct food item visible, first write 'look': "
    "one short factual phrase on what you see (colour, texture, shape, toppings, sauce, how it was cooked), then 'name': the "
    "most specific common English name that fits that description, including toppings or sauces that are part of the dish, "
    "never a category word such as 'fruit', 'vegetable', 'meat', 'food' or 'side'. Also give the container ('plate', "
    "'bowl', 'cup', 'other'). Do not list utensils, the table or any surface, drinks, or the container itself. Do not merge "
    "distinct items. Answer with JSON only: {\"items\": [{\"look\": str, \"name\": str, \"container\": str}]}")
PROMPT_TOP3 = (
    PROMPT_SPECIFIC.split(" Also give main ingredients")[0] + " Also give 'alternatives': the two next most likely specific names for "
    "that item, in order. Also give the container ('plate', 'bowl', 'cup', 'other'). Do not list utensils, the table or any "
    "surface, drinks, or the container itself. Do not merge distinct items. Do not explain. Answer with JSON only: "
    "{\"items\": [{\"name\": str, \"alternatives\": [str], \"container\": str}]}")
PROMPT_BOXES = (
    "Locate every distinct food item on the plate or in the bowl (not utensils, drinks, the table or the container). "
    "Answer with JSON only: {\"items\": [{\"bbox_2d\": [x1, y1, x2, y2]}]} with coordinates scaled to 0-1000 of the image width and height.")
PROMPT_ONE = ("The image is a close-up of food. Name ONLY the single food item in the centre of the image, with the most specific "
              "common English name a diner would use, including a topping or sauce that is part of it; never a category word such as "
              "'fruit', 'vegetable', 'meat' or 'food'. Answer with JSON only: {\"items\": [{\"name\": str}]}")

_S = {"type": "string"}


def _obj(**kw):
    return {"type": "object", "properties": kw, "required": list(kw), "additionalProperties": False}


def _arr(x):
    return {"type": "array", "items": x}


SCHEMA = {  # one schema per prompt style
    "dish": _obj(items=_arr(_obj(name=_S, ingredients=_arr(_S), container=_S))),
    "desc": _obj(items=_arr(_obj(look=_S, name=_S, container=_S))),
    "top3": _obj(items=_arr(_obj(name=_S, alternatives=_arr(_S), container=_S))),
    "boxes": _obj(items=_arr(_obj(bbox_2d=_arr({"type": "integer"})))),
    "one": _obj(items=_arr(_obj(name=_S))),
}


def _ask(frames, text, schema, temp=0.0, n=1, multiview=True) -> list[str]:
    p = (NOTE.format(n=len(frames)) if multiview and len(frames) > 1 else "") + text
    kw = dict(temperature=temp, top_p=1.0, n=n) if temp else dict(temperature=0)
    r = _client().chat.completions.create(
        model=MODEL(), messages=[_user(frames, p)], **kw,
        response_format={"type": "json_schema", "json_schema": {"name": "foods", "schema": schema, "strict": True}})
    return [c.message.content for c in r.choices]


def _items(text: str) -> list[dict]:
    """Parsed items with a non-empty name (lower-cased); unparseable text is an empty answer."""
    try:
        raw = json.loads(text[text.find("{"):text.rfind("}") + 1]).get("items", [])
    except ValueError:
        return []
    out = []
    for i in raw:
        if isinstance(i, dict) and str(i.get("name", "")).strip():
            out.append({**i, "name": str(i["name"]).strip().lower()})
    return out


def _vote(crops, prompt, schema, calls):
    """joint answer + one per view over the same prompt, then majority (the production structure with a different prompt)."""
    ans = [_items(_ask(crops, prompt, schema)[0])] + [_items(_ask([c], prompt, schema)[0]) for c in crops]
    calls[0] += len(ans)
    items = vote_items(ans)
    alts = {}
    for a in ans:
        for i in a:
            alts.setdefault(_norm(i["name"]), [_norm(x) for x in i.get("alternatives", []) if str(x).strip()])
    return items, {i["name"]: alts.get(_norm(i["name"]), []) for i in items}, ans


def _gcrop(crops, calls):
    import numpy as np
    img = crops[0]
    h, w = img.shape[:2]
    boxes = []
    for i in _items_raw(_ask([img], PROMPT_BOXES, SCHEMA["boxes"])[0]):
        b = i.get("bbox_2d")
        if isinstance(b, list) and len(b) == 4:
            x0, y0, x1, y1 = (min(max(float(v), 0), 1000) for v in b)
            if x1 - x0 >= 40 and y1 - y0 >= 40:   # at least 4 % of the crop side
                boxes.append((x0 * w / 1000, y0 * h / 1000, x1 * w / 1000, y1 * h / 1000))
    calls[0] += 1
    boxes = sorted(boxes, key=lambda b: -(b[2] - b[0]) * (b[3] - b[1]))[:6]
    names, items = {}, []
    for b in boxes:
        a = _items(_ask([naming.crop_view(np.asarray(img), b, pad=0.15, min_frac=0.3, side=512)], PROMPT_ONE, SCHEMA["one"], multiview=False)[0])
        calls[0] += 1
        if a and _norm(a[0]["name"]) not in names:
            names[_norm(a[0]["name"])] = 1
            items.append({"name": a[0]["name"], "votes": 1.0})
    return items


def _items_raw(text):
    try:
        return json.loads(text[text.find("{"):text.rfind("}") + 1]).get("items", [])
    except ValueError:
        return []


def name_variant(crops, variant: str, base_ans=None) -> dict:
    """base_ans: precomputed base answers (joint + per view) so base/sv do not repeat the same greedy calls."""
    calls = [0]
    alts = {}
    if variant in ("base", "sv"):
        ans = base_ans or [naming.name_scan(crops)] + [naming.name_scan([c]) for c in crops]
        if variant == "sv":
            ans = ans + [_items(t) for t in _ask(crops, PROMPT_SPECIFIC, naming._schema(PROMPT_SPECIFIC), TEMP, NSAMP)]
        items = vote_items(ans)
    elif variant == "dish":
        items, alts, ans = _vote(crops, PROMPT_DISH, SCHEMA["dish"], calls)
    elif variant == "desc":
        items, alts, ans = _vote(crops, PROMPT_DESC, SCHEMA["desc"], calls)
    elif variant == "top3":
        items, alts, ans = _vote(crops, PROMPT_TOP3, SCHEMA["top3"], calls)
    elif variant == "gcrop":
        items = _gcrop(crops, calls)
        ans = None
        if not items:   # no usable box: fall back to the production answer (counted in the log)
            items = vote_items([naming.name_scan(crops)])
            return {"items": items, "alts": {}, "calls": calls[0], "fallback": True}
    else:
        raise ValueError(variant)
    return {"items": items, "alts": alts, "calls": calls[0], "answers": ans if variant in ("base", "sv") else None}
