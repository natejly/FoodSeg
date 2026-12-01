"""Opt-in GPT "calorie density" assist (results/agentic_food/GPT_ASSIST.md): the two-step prompt, schemas and L1 candidate retrieval of the
agentic_food study, shared by the offline eval (eval/agentic_food.py, eval/agentic_hybrid.py import from here) and the main path
(foodscan.main._price), so offline and production cannot drift.

assist() sends crops + scan size + L1 candidates to the model and returns ONLY a name, an FNDDS pick (code, per-100 g values) and a confidence.
It never returns or sets a density or a kind; mass stays the pipeline's. Any failure returns None (the caller falls back to L1).
The key comes from the environment or the repo .env only and is never logged.
"""
from __future__ import annotations

import base64
import json
import os
from pathlib import Path

from . import density_table as dt
from . import matching as M
from . import nutrition as N
from .name_fusion import eff

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_MODEL = "gpt-6.2-sol"
N_VIEWS, K_FN, K_DN, MAX_FN, MAX_DN = 3, 3, 3, 10, 8
KINDS = ["solid", "pile", "piece", "single", "topping", "leaf"]
TIMEOUT_S = 60.0
COMPONENTS = {"type": "array", "items": {"type": "object", "additionalProperties": False, "required": ["name", "mass_fraction", "fndds_id"],
                                         "properties": {"name": {"type": "string"}, "mass_fraction": {"type": "number"}, "fndds_id": {"type": "string"}}}}
QUESTIONS = {"type": "array", "items": {"type": "string"}}


def check_model(model: str) -> str:
    if "astra" in model.lower() or "-healthcare" in model.lower():
        raise ValueError(f"model {model!r} is not allowed")
    return model


def candidates(names: list[str], mf: int = MAX_FN, md: int = MAX_DN) -> dict:
    M.set_level("L1b")
    fn, dn = {}, {}
    for n in names:
        if eff(n) == "food":
            continue
        for r in N.fndds_ranked(n, K_FN):
            fn.setdefault(r["code"], dict(code=r["code"], desc=r["desc"], kcal100=r["nutr"]["kcal"], via=n))
        for r, _ in dt.default_table().rank(n, K_DN):
            dn.setdefault(r.food, dict(food=r.food, kind=r.kind, bulk=r.bulk, material=r.material, via=n))
    fn, dn = list(fn.values())[:mf], list(dn.values())[:md]
    for i, c in enumerate(fn):
        c["id"] = f"F{i + 1}"
    for i, c in enumerate(dn):
        c["id"] = f"D{i + 1}"
    return {"fn": fn, "dn": dn}



# ---------------------------------------------------------------- variant 2: two calls per item (name from images, then chart pick from the union)
SYSTEM1 = ("You identify one food item from crops of a 3D scan. Name it with a short, specific, generic food name as in a nutrition table "
           "(e.g. 'avocado', 'applesauce', 'chicken breast, grilled'), from the images and the measured size only. Name the food, not its portion or shape: no words like half, slice, piece, bowl. confidence is 0 to 1.")
SCHEMA1 = {"type": "object", "additionalProperties": False, "required": ["name", "confidence"],
           "properties": {"name": {"type": "string"}, "confidence": {"type": "number"}}}
SCHEMA2 = {"type": "object", "additionalProperties": False, "required": [
    "name", "differs_from_vlm", "is_composite", "components", "fndds_id", "density_id", "adjusted_bulk_g_ml", "density_reason", "kind_override",
    "kind_override_reason", "confidence", "questions"], "properties": {
        "name": {"type": "string"}, "differs_from_vlm": {"type": "boolean"}, "is_composite": {"type": "boolean"},
        "components": COMPONENTS, "fndds_id": {"type": "string"}, "density_id": {"type": "string"},
        "adjusted_bulk_g_ml": {"type": ["number", "null"]}, "density_reason": {"type": "string"},
        "kind_override": {"type": ["string", "null"], "enum": KINDS + [None]}, "kind_override_reason": {"type": "string"},
        "confidence": {"type": "number"}, "questions": QUESTIONS}}
SYSTEM2 = (
    "You ground one food item's nutrition and density in a reference chart. You see crops of the item, scan measurements, your own earlier name, "
    "and the names a small vision model (the 'VLM') considered; chart candidates were retrieved for ALL of those names. Rules: "
    "(1) Anchor on the chart. Choose the FNDDS entry (kcal per 100 g) and the density row that best describe the item; the chart's BULK g/mL is the density. "
    "Pick the row's bulk value as it is, or give adjusted_bulk_g_ml (a BULK g/mL value) ONLY with a visual or physical reason in density_reason "
    "(cooking state, packing, raw vs cooked, whole vs cut-up, air gaps); otherwise adjusted_bulk_g_ml is null. Never give a material density. "
    "(2) name is your final name, short and generic, without portion or shape words such as half, slice, piece (it may keep your earlier name, take one of the VLM's, or be new); differs_from_vlm is true when it differs from the VLM top-1. "
    "(3) fndds_id and density_id must be ids from the lists (F1.., D1..) or \"none\". "
    "(4) Do not choose a kind. Our code assigns it from your name (whole items and halves such as an avocado half or an apple are 'single', cut-up or loose food is 'pile', "
    "sauces 'topping'). Set kind_override (solid / pile / piece / single / topping / leaf) only if that rule would clearly be wrong, and give kind_override_reason; else null and an empty reason. "
    "Our code computes mass from volume; do not compute mass. "
    "(5) If the item is a visibly mixed dish, set is_composite true and list components with mass_fraction summing to 1 and a fndds_id each (else empty list). "
    "(6) questions: at most 2 short questions you would ask the user if uncertain (confidence below 0.6), else empty. confidence is 0 to 1 for the name.")


def _img_content(images):
    """images: file paths or JPEG bytes."""
    b = lambda p: p if isinstance(p, bytes) else Path(p).read_bytes()      # noqa: E731
    return [{"type": "input_image", "image_url": "data:image/jpeg;base64," + base64.b64encode(b(p)).decode(), "detail": "low"} for p in images]


def geom_text(rec: dict, container: str | None = None) -> str:
    fill = rec["carved"] / max(rec["fp"] * rec["hh"] / 10.0, 1e-6)
    return (f"Crops: {N_VIEWS} views of the item (cropped around it).\nMeasured by the scan: volume {rec['carved']:.0f} mL, height {rec['hh'] / 10:.1f} cm, "
            f"footprint {rec['fp']:.0f} cm2, fill ratio volume/(footprint x height) {fill:.2f}." + (f" Container guess from the VLM: {container}." if container else ""))


def payload_s1(model: str, rec: dict, images: list, effort: str = "medium") -> dict:
    return dict(model=model, instructions=SYSTEM1, input=[{"role": "user", "content": _img_content(images) + [{"type": "input_text", "text": geom_text(rec)}]}],
                max_output_tokens=4000, reasoning={"effort": effort}, text={"format": {"type": "json_schema", "name": "food_name", "strict": True, "schema": SCHEMA1}})


def payload_s2(model: str, b: dict, effort: str = "medium") -> dict:
    return dict(model=model, instructions=SYSTEM2, input=[{"role": "user", "content": _img_content(b["images"]) + [{"type": "input_text", "text": b["text"]}]}],
                max_output_tokens=6000, reasoning={"effort": effort}, text={"format": {"type": "json_schema", "name": "food_step", "strict": True, "schema": SCHEMA2}})


def s2_text(geom: dict, container: str | None, own_name: str, vlm_names: list[str], c: dict) -> str:
    """The step-2 user text (shared by the eval's build2 and assist)."""
    vn = vlm_names or ["food"]
    return (geom_text(geom, container) + f"\nYour earlier name: \"{own_name}\". VLM name (top-1): \"{vn[0]}\". Other names the VLM sampled: {', '.join(vn[1:]) or '(none)'}.\n"
            f"Name the pipeline's rules would give '{own_name}': kind '{dt.infer_kind(eff(own_name), None)[0]}'.\n"
            + "FNDDS candidates (listed first for your earlier name):\n" + ("\n".join(f"{x['id']}) {x['desc']}: {x['kcal100']:.0f} kcal/100 g (from name '{x['via']}')" for x in c["fn"]) or "(none)")
            + "\nDensity-chart candidates (bulk density as served):\n" + ("\n".join(f"{x['id']}) {x['food']}: bulk {x['bulk']:.2f} g/mL (from name '{x['via']}')" for x in c["dn"]) or "(none)"))


def pick_per100(ans: dict | None, fn_cands: list[dict]) -> dict | None:
    """Per-100 g values (kcal, protein_g, carb_g, fat_g) + code of GPT's chosen FNDDS entry, or None ("none", invalid id, no answer).
    A composite answer is the fraction-weighted mean over its valid components (as the offline hybrid scored it)."""
    if not ans:
        return None
    fn = {x["id"]: x["code"] for x in fn_cands}

    def row(i):
        r = N.fndds_by_code(fn[i]) if i in fn else None
        return r if r and r.get("kcal") is not None else None
    if ans.get("is_composite") and ans.get("components"):
        s = sum(max(c["mass_fraction"], 0) for c in ans["components"]) or 1.0
        ks = [(max(c["mass_fraction"], 0) / s, row(c["fndds_id"]), fn[c["fndds_id"]]) for c in ans["components"] if row(c["fndds_id"])]
        w = sum(x for x, _, _ in ks)
        if w > 0.5:
            out = {k: sum(x * r[k] for x, r, _ in ks) / w for k in ("kcal", "protein_g", "carb_g", "fat_g")}
            return {**out, "code": "+".join(c for _, _, c in ks), "composite": True}
    r = row(ans.get("fndds_id"))
    return {**{k: float(r[k]) for k in ("kcal", "protein_g", "carb_g", "fat_g")}, "code": str(r["food_code"]), "composite": False} if r else None


def item_crops(scan_dir: Path, masks_dir: Path, mask_ids, n: int = N_VIEWS, margin: float = 0.15) -> list[bytes]:
    """Up to n JPEG crops of the item: the frames where its mask is largest, cropped to the mask box plus a margin."""
    import io

    import numpy as np
    from PIL import Image
    ids, found = list(mask_ids), []
    for p in sorted(Path(masks_dir).glob("*.png")):
        m = np.asarray(Image.open(p))
        sel = np.isin(m, ids)
        if sel.any() and (Path(scan_dir) / "rgb" / f"{p.stem}.jpg").exists():
            found.append((int(sel.sum()), p.stem, sel))
    out = []
    for _, stem, sel in sorted(found, key=lambda t: -t[0])[:n]:
        img = Image.open(Path(scan_dir) / "rgb" / f"{stem}.jpg").convert("RGB")
        ys, xs = np.nonzero(sel)
        fx, fy = img.width / sel.shape[1], img.height / sel.shape[0]
        mx, my = (xs.max() - xs.min() + 1) * margin, (ys.max() - ys.min() + 1) * margin
        box = (max(0, int((xs.min() - mx) * fx)), max(0, int((ys.min() - my) * fy)), min(img.width, int((xs.max() + 1 + mx) * fx)), min(img.height, int((ys.max() + 1 + my) * fy)))
        buf = io.BytesIO()
        img.crop(box).save(buf, "JPEG", quality=85)
        out.append(buf.getvalue())
    return out


def _make_client():
    """OpenAI client from the environment or the repo .env; None when there is no key (the key is never logged or returned)."""
    try:
        from dotenv import load_dotenv
        load_dotenv(ROOT / ".env")
    except ImportError:
        pass
    if not os.environ.get("OPENAI_API_KEY"):
        return None
    from openai import OpenAI
    return OpenAI(timeout=TIMEOUT_S, max_retries=1)


def assist(crops: list, vlm_names: list[str], geom: dict, container: str | None = None, model: str = DEFAULT_MODEL,
           cl=None, effort: str = "medium") -> dict | None:
    """Two calls (name from the crops, then FNDDS pick among L1 candidates of GPT's name + the VLM names).
    crops: JPEG bytes / paths; geom: {"carved": mL, "fp": cm2, "hh": mm}. Returns {name, code, confidence, per100, composite, model} or None on
    ANY failure (no crops, no key, API error / timeout, bad JSON, "none", invalid id). Never returns a density or a kind."""
    check_model(model)
    if not crops:
        return None
    try:
        cl = cl or _make_client()
        if cl is None:
            return None
        names = [n for n in vlm_names if n]
        a1 = json.loads(cl.responses.create(**payload_s1(model, geom, crops, effort)).output_text)
        own = str(a1["name"]).strip()
        all_names = [own] + [n for n in names if n.lower() != own.lower()]
        M.set_level("L1b")
        c = candidates(all_names, 12, 9)
        b = dict(images=crops, text=s2_text(geom, container, own, names, c))
        a2 = json.loads(cl.responses.create(**payload_s2(model, b, effort)).output_text)
        per = pick_per100(a2, c["fn"])
        if per is None:
            return None
        return dict(name=str(a2.get("name") or own), code=per["code"], confidence=float(a2.get("confidence", 0.0)),
                    per100={k: per[k] for k in ("kcal", "protein_g", "carb_g", "fat_g")}, composite=per["composite"], model=model)
    except Exception as e:      # noqa: BLE001  (any API / parse failure falls back to L1; log the type only, never the message: it can echo request headers)
        print(f"[gpt_assist] fallback to L1: {type(e).__name__}")
        return None
