"""Calorie fallback for a food name the nutrition table cannot price: an LLM breaks the food down into ingredients.

Chain for an item's per-100 g nutrition (foodscan.main applies it; `price_per100` is the one entry point):
  1. the existing table match (nutrition.local_per100g; unchanged, tried first, never overridden);
  2. LLM ingredient decomposition (this module): the LLM names the food's typical ingredients with mass fractions as served (cooked
     weights), each ingredient is matched to the table with the SAME matcher as step 1, the mass-weighted mean is the item's per-100 g.
     A single-ingredient food ("orzo") is the 1-ingredient case: the LLM returns the canonical synonym ("pasta");
  3. nutrition.generic_per100g (median of common foods), flagged low confidence.
Only name text is sent to the LLM, and only to the OpenAI-compatible endpoint the naming stage already uses (OPENAI_BASE_URL /
OPENAI_API_KEY / NAMING_MODEL: the local vLLM Qwen3-VL server). With OPENAI_BASE_URL unset nothing is sent anywhere (no default to api.openai.com).
No endpoint / unreachable / slow (TIMEOUT_S) / bad answer -> next fallback, never an exception. After the first connection failure the endpoint is
not tried again in the process (no per-item timeouts).

The LLM answers are cached on disk keyed by (model, PROMPT_VERSION, normalised name); the cache stores the raw answer text, not the matched values,
so a cache hit re-validates and re-matches against the current table. data/density/kcal_fallback_cache.json ships with the repo (the names of the
benchmark sets), so offline runs are deterministic; new answers are written to $KCAL_FALLBACK_CACHE (default ~/.cache/foodseg/kcal_fallback_cache.json); the shipped file is read-only at run time.
results/kcal_fallback/README.md has the measurements.
"""
from __future__ import annotations

import json
import math
import os
import re
import tempfile
from pathlib import Path

PROMPT_VERSION = "v1"
DEFAULT_MODEL = "Qwen/Qwen3-VL-8B-Instruct"       # naming.name_foods' default; NAMING_MODEL overrides
TIMEOUT_S = 20.0
MAX_TOKENS = 400
MAX_INGREDIENTS = 8
SUM_RANGE = (0.8, 1.2)               # raw fractions summing outside this are rejected, inside it are renormalised
MIN_MATCHED = 0.8                    # share of the (renormalised) mass that must match a table row
KCAL_RANGE = (5.0, 900.0)            # plausible kcal per 100 g of food as served
KEYS = ("kcal", "protein_g", "carb_g", "fat_g")
SHIPPED_CACHE = Path(__file__).resolve().parents[2] / "data" / "density" / "kcal_fallback_cache.json"

SYSTEM = (
    "You are a nutrition database assistant. Given the name of a food as served on a plate, list its typical ingredients with each ingredient's "
    "share of the food's total weight as served: cooked weights, including water absorbed in cooking, not dry weights. Name each ingredient as a short "
    "common English food name, in the state it is eaten ('cooked pasta', 'white rice', 'grilled chicken breast', 'olive oil'). If the food is a single "
    "ingredient, return one ingredient with fraction 1.0 whose name is the closest common food name. Use at most 8 ingredients; fractions are positive "
    "numbers that sum to 1. Do not explain. Answer with JSON only: {\"ingredients\": [{\"name\": str, \"fraction\": number}]}")
FEWSHOT = (
    ("couscous", {"ingredients": [{"name": "couscous", "fraction": 1.0}]}),
    ("chicken fajita", {"ingredients": [{"name": "grilled chicken breast", "fraction": 0.45}, {"name": "cooked bell pepper", "fraction": 0.25},
                                         {"name": "cooked onion", "fraction": 0.2}, {"name": "flour tortilla", "fraction": 0.1}]}),
)

_DOWN = [False]          # set after the first connection failure: the endpoint is not retried in this process
_CACHE: dict = {}        # path -> entries dict (loaded once per process)


# ---------------------------------------------------------------- cache
def norm_name(name: str) -> str:
    return " ".join(re.sub(r"[^a-z0-9' ]+", " ", str(name).lower().replace("_", " ")).split())


def model_name() -> str:
    return os.environ.get("NAMING_MODEL") or DEFAULT_MODEL


def cache_key(model: str, name: str) -> str:
    return f"{model}|{PROMPT_VERSION}|{norm_name(name)}"


def _write_path() -> Path:
    """New answers go to $KCAL_FALLBACK_CACHE, else a per-user cache; the shipped (tracked) file is only ever read here, never rewritten by a run."""
    return Path(os.environ.get("KCAL_FALLBACK_CACHE") or Path.home() / ".cache" / "foodseg" / "kcal_fallback_cache.json")


def _load(path: Path) -> dict:
    p = str(path)
    if p not in _CACHE:
        try:
            _CACHE[p] = dict(json.loads(path.read_text()).get("entries", {}))
        except (OSError, ValueError, AttributeError):
            _CACHE[p] = {}
    return _CACHE[p]


def cache_get(model: str, name: str) -> str | None:
    key = cache_key(model, name)
    for p in (_write_path(), SHIPPED_CACHE):
        hit = _load(p).get(key)
        if hit is not None:
            return hit["raw"]
    return None


def cache_put(model: str, name: str, raw: str) -> None:
    """Add an answer to the writable cache (atomic rename; re-reads the file first so parallel runs merge). Any I/O error is ignored: a cache is never a reason to fail."""
    path, key = _write_path(), cache_key(model, name)
    ent = _load(path)
    ent[key] = {"raw": raw}
    try:
        try:
            disk = json.loads(path.read_text()).get("entries", {})
        except (OSError, ValueError):
            disk = {}
        disk.update(ent)
        ent.update(disk)
        path.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=".kcalfb_", suffix=".tmp")
        with os.fdopen(fd, "w") as f:
            json.dump({"prompt_version": PROMPT_VERSION, "entries": dict(sorted(disk.items()))}, f, indent=1, sort_keys=True)
        os.replace(tmp, path)
    except OSError:
        pass


def reset() -> None:
    """Forget the in-process cache and the 'endpoint down' flag (tests, long-lived servers)."""
    _CACHE.clear()
    _DOWN[0] = False


# ---------------------------------------------------------------- the LLM
def messages_for(name: str) -> list[dict]:
    msgs = [{"role": "system", "content": SYSTEM}]
    for q, a in FEWSHOT:
        msgs += [{"role": "user", "content": q}, {"role": "assistant", "content": json.dumps(a)}]
    return msgs + [{"role": "user", "content": str(name).strip()}]


def endpoint_configured() -> bool:
    return bool(os.environ.get("OPENAI_BASE_URL"))


def default_chat(messages: list[dict], model: str) -> str:
    """One chat completion on the naming stage's OpenAI-compatible endpoint (temperature 0, JSON mode, short timeout, no retries). Raises on any failure."""
    from openai import OpenAI
    client = OpenAI(base_url=os.environ["OPENAI_BASE_URL"], api_key=os.environ.get("OPENAI_API_KEY", "EMPTY"), timeout=TIMEOUT_S, max_retries=0)
    resp = client.chat.completions.create(model=model, messages=messages, temperature=0.0, max_tokens=MAX_TOKENS, response_format={"type": "json_object"})
    return resp.choices[0].message.content or ""


def ask(name: str, chat=None, model: str | None = None) -> tuple[str | None, str, bool, str | None]:
    """(raw answer or None, model, cache_hit, error). Cache first; then `chat` (default: the endpoint, only if configured and not already found down)."""
    model = model or model_name()
    raw = cache_get(model, name)
    if raw is not None:
        return raw, model, True, None
    if chat is None:
        if not endpoint_configured():
            return None, model, False, "no LLM endpoint configured (OPENAI_BASE_URL unset) and no cached answer"
        if _DOWN[0]:
            return None, model, False, "LLM endpoint unreachable earlier in this process"
        chat = default_chat
    try:
        raw = chat(messages_for(name), model)
    except Exception as e:      # noqa: BLE001  (connection refused, timeout, HTTP error, missing openai package: all mean "no answer")
        if chat is default_chat:
            _DOWN[0] = True
        return None, model, False, f"LLM call failed: {type(e).__name__}"
    if not isinstance(raw, str) or not raw.strip():
        return None, model, False, "empty LLM answer"
    cache_put(model, name, raw)
    return raw, model, False, None


# ---------------------------------------------------------------- validation
def parse_answer(raw: str) -> list[dict]:
    """[{name, fraction}] from the raw text; ValueError when it is not the expected JSON (1..MAX_INGREDIENTS ingredients, positive finite fractions, non-empty names)."""
    t = raw.strip()
    if t.startswith("```"):
        t = t.strip("`")
        t = t[t.find("{"):] if "{" in t else t
    i, j = t.find("{"), t.rfind("}")
    try:
        data = json.loads(t[i:j + 1] if i >= 0 and j > i else t)
    except ValueError as e:
        raise ValueError("not JSON") from e
    ing = data.get("ingredients") if isinstance(data, dict) else data
    if not isinstance(ing, list):
        raise ValueError("no ingredients list")
    if not 1 <= len(ing) <= MAX_INGREDIENTS:
        raise ValueError(f"{len(ing)} ingredients (need 1-{MAX_INGREDIENTS})")
    out = []
    for x in ing:
        if not isinstance(x, dict) or not isinstance(x.get("name"), str) or not x["name"].strip():
            raise ValueError("ingredient without a name")
        try:
            fr = float(x.get("fraction"))
        except (TypeError, ValueError):
            raise ValueError("ingredient without a numeric fraction") from None
        if not math.isfinite(fr) or fr <= 0:
            raise ValueError("fraction not positive")
        out.append({"name": x["name"].strip(), "fraction": fr})
    return out


def _clean(ingredient: str) -> str:
    return " ".join(ingredient.replace(",", " ").split())


def decompose(name: str, per100_fn=None, chat=None, model: str | None = None) -> dict:
    """LLM ingredient decomposition of one food name, priced with `per100_fn` (default nutrition.local_per100g: the table matcher the main path uses).
    {"ok": True, "per100": {kcal, protein_g, carb_g, fat_g, source: "llm_ingredients", matched}, "provenance": {...}} or {"ok": False, "reason": str, "provenance": {...}}."""
    if per100_fn is None:
        from .nutrition import local_per100g as per100_fn
    raw, model, hit, err = ask(name, chat, model)
    prov = {"kind": "llm_ingredients", "model": model, "prompt_version": PROMPT_VERSION, "cache_hit": hit}
    if raw is None:
        return {"ok": False, "reason": err, "provenance": {**prov, "error": err}}

    def reject(why):
        return {"ok": False, "reason": why, "provenance": {**prov, "rejected": why, "raw": raw[:500]}}
    try:
        ings = parse_answer(raw)
    except ValueError as e:
        return reject(f"invalid answer: {e}")
    total = sum(x["fraction"] for x in ings)
    if not SUM_RANGE[0] <= total <= SUM_RANGE[1]:
        return reject(f"fractions sum to {total:.2f}, outside {SUM_RANGE}")
    for x in ings:
        x["fraction"] /= total
    rows, dropped = [], []
    for x in ings:
        try:
            p = per100_fn(_clean(x["name"]))
        except Exception:       # noqa: BLE001  (a matcher fault on one odd ingredient is a miss, not a crash)
            p = None
        if p is None or any(p.get(k) is None for k in KEYS):
            dropped.append({"name": x["name"], "fraction": round(x["fraction"], 4)})
        else:
            rows.append((x, p))
    matched = sum(x["fraction"] for x, _ in rows)
    if matched < MIN_MATCHED:
        return reject(f"only {matched:.0%} of the mass matched a table row (need {MIN_MATCHED:.0%}); unmatched: {', '.join(d['name'] for d in dropped)}")
    per = {k: sum(x["fraction"] * p[k] for x, p in rows) / matched for k in KEYS}
    if not KCAL_RANGE[0] <= per["kcal"] <= KCAL_RANGE[1]:
        return reject(f"{per['kcal']:.0f} kcal/100 g outside the plausible range {KCAL_RANGE}")
    prov.update(fraction_sum_raw=round(total, 4), matched_mass=round(matched, 4), dropped=dropped, per_100g={k: round(v, 3) for k, v in per.items()},
                ingredients=[{"name": x["name"], "fraction": round(x["fraction"] / matched, 4), "matched": p.get("matched"), "source": p.get("source"),
                              "kcal_per_100g": p["kcal"]} for x, p in rows])
    return {"ok": True, "per100": {**per, "source": "llm_ingredients", "matched": f"{len(rows)} ingredient(s) by LLM ({model})"}, "provenance": prov}


# ---------------------------------------------------------------- the chain
def is_generic(name: str) -> bool:
    from .name_fusion import eff
    return eff(name) == "food"


def price_per100(name: str, table_fn=None, generic_fn=None, enabled=True, chat=None, per100_fn=None, model: str | None = None):
    """The whole chain for one name -> (per100 dict or None, provenance dict, warning text or None).
    provenance["kind"]: "table" | "llm_ingredients" | "generic" | "none". table_fn / generic_fn default to nutrition.local_per100g / generic_per100g.
    Only step 1 runs when `enabled` is falsy (then a miss is "none"), and an unnamed ("food") item goes to the generic median without asking the LLM."""
    from . import nutrition as N
    table_fn = table_fn or N.local_per100g
    generic_fn = generic_fn or N.generic_per100g
    if name != "food":                      # same rule as run_meal / main._price: only the literal unnamed item skips the table
        per = table_fn(name)
        if per is not None:
            return per, {"kind": "table"}, None
    if is_generic(name):                    # a category word ("meat") says nothing a breakdown could use
        g = generic_fn()
        return (g, {"kind": "generic"}, "unnamed item, generic nutrition (low confidence)") if g else (None, {"kind": "none"}, f"no nutrition data for '{name}'")
    trail = None
    if enabled:
        r = decompose(name, per100_fn or table_fn, chat, model)
        if r["ok"]:
            n = len(r["provenance"]["ingredients"])
            return r["per100"], r["provenance"], f"no table row for '{name}': priced from an LLM ingredient breakdown ({n} ingredient(s), {r['provenance']['model']})"
        trail = r["reason"]
    g = generic_fn()
    why = f"no table row for '{name}'" + (f" and no valid LLM breakdown ({trail})" if trail else "")
    if g:
        return g, {"kind": "generic", "fallback_reason": trail}, f"{why}: generic nutrition (low confidence)"
    return None, {"kind": "none", "fallback_reason": trail}, f"{why}, no generic fallback available"
