#!/usr/bin/env python3
"""kcalpath P6: LLM composite construction. Prompt, answer schema, strict/tolerant parsing, the mixing math, table resolution and the runner.

The model sees ONLY a food name (optionally a stated measured volume, optionally crops) and the results of its own table searches. No weight, kcal or
category of any evaluation item is ever put in a prompt. Mock-tested only: no API call has been made with this code.

Mixing math (components i with weight w_i, bulk density d_i g/mL, energy k_i kcal/100 g)
  MASS basis   m_i = w_i / sum w          kcal/100g = sum m_i k_i      density = 1 / sum(m_i / d_i)   (harmonic)     kcal/mL = kcal/100g * density / 100
  VOLUME basis v_i = w_i / sum w          density = sum v_i d_i        kcal/mL = sum v_i d_i k_i / 100             kcal/100g = 100 kcal/mL / density
Range propagation (combine): every component carries (d_lo, d_hi, k_lo, k_hi). Given values are used; missing ones default to d +-20 % and k +-10 %.
The composite low/high of density, kcal/100g and kcal/mL are the min / max of the formula over ALL 2^(2n) corner combinations of those component
bounds (each output is linear-fractional in every single input, so its extremes sit at corners). resolve() then WIDENS that interval with the model's
own stated range (union), so the final interval is never narrower than what the model claimed. Weights are not varied (they are the model's decomposition).
"""
from __future__ import annotations

import argparse
import itertools
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools import kcalpath_llm as L  # noqa: E402

MAX_COMPONENTS = 6
D_REL, K_REL = 0.20, 0.10

# ------------------------------------------------------------------------------------------------------------------ prompt + schema

SYSTEM = """You construct nutrition numbers for a food from reference tables. You are given the name of one food as served. You must return the bulk density \
of the food as served (grams per millilitre of the heap, pile or bowl it occupies, including air gaps between pieces; NOT the density of the solid material) and \
its energy density (kcal per 100 g and kcal per mL).

Tools (all local, read-only, tables only): search_nutrition (USDA FNDDS 2019-2020, kcal per 100 g, with FNDDS codes), nutrition (one FNDDS code), \
search_density (bulk-density rows in g/mL pooled from five sources with provenance), density_stats (per-source min/median/max), kinds (explains pile / pieces / \
puree / liquid / solid / leaf / single / topping and packing cautions), search_kcal_per_ml (rows with kcal per 100 g, g/mL and kcal per mL; may be unavailable).

Procedure.
1. Search the tables for the food itself. If one table food is a close reference for it (same food, same preparation state), set strict_match to true, return that \
single food as the only component with weight 1, and set table_row_unchanged to true when you use its table values as they are.
2. Otherwise decompose the food into k reference foods, 1 <= k <= 6, each found through the tools (a mixed dish, a sandwich, a casserole, a salad with dressing, a \
stew). For each component give: a short name; the FNDDS code whose kcal per 100 g you use (fndds_code, digits only); where its bulk density comes from \
(density_source = one of hand_table, hand_fao15, fndds_cup, ausnut, fao_infoods, and density_row = the exact row name returned by search_density; for an FNDDS \
household-measure density use density_source fndds_cup and the row name returned) or, alternatively, a row of the kcal-per-mL table (kcal_ml_row = its code or \
exact description); your own numbers for that component (est_bulk_density_g_ml, est_kcal_per_100g); and its weight in the mixture.
3. weight_basis is "mass" when the component weights are mass proportions (grams) and "volume" when they are volume proportions (mL). State one basis for all \
components. Think about which is natural: a salad dressing is better described by volume of oil, a stew by mass of ingredients.
4. Give the composite: bulk_density_g_ml {estimate, low, high} for the food as served, kcal_per_100g {estimate, low, high}, kcal_per_ml {estimate, low, high}; \
low and high are an 80 percent range. Mixed foods are NOT the average of their parts: densities of mixtures combine harmonically by mass or linearly by volume.
5. confidence is 0 to 1. reasoning is a few sentences. sources_used lists the table rows you relied on (for example "FNDDS 11111111", "hand_table: white rice cooked").

Use the tools before answering; do not invent FNDDS codes or row names. If a table does not contain something, say so in reasoning and use your best estimate \
for that component with a wider range. Your final message must be exactly one JSON object matching the schema, with no text around it."""

_NUM = {"type": "number"}
_NUM_N = {"type": ["number", "null"]}
_STR_N = {"type": ["string", "null"]}


def _rng(est_null: bool = False) -> dict:
    return {"type": "object", "additionalProperties": False, "required": ["estimate", "low", "high"], "properties": {"estimate": _NUM, "low": _NUM, "high": _NUM}}


ANSWER_SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": ["food_name", "strict_match", "table_row_unchanged", "weight_basis", "components", "bulk_density_g_ml", "kcal_per_100g", "kcal_per_ml",
                 "confidence", "reasoning", "sources_used"],
    "properties": {
        "food_name": {"type": "string"},
        "strict_match": {"type": "boolean"},
        "table_row_unchanged": {"type": "boolean"},
        "weight_basis": {"type": "string", "enum": ["mass", "volume"]},
        "components": {
            "type": "array",
            "items": {
                "type": "object", "additionalProperties": False,
                "required": ["name", "fndds_code", "density_source", "density_row", "kcal_ml_row", "est_bulk_density_g_ml", "est_kcal_per_100g", "weight"],
                "properties": {"name": {"type": "string"}, "fndds_code": _STR_N, "density_source": _STR_N, "density_row": _STR_N, "kcal_ml_row": _STR_N,
                               "est_bulk_density_g_ml": _NUM_N, "est_kcal_per_100g": _NUM_N, "weight": _NUM},
            },
        },
        "bulk_density_g_ml": _rng(),
        "kcal_per_100g": _rng(),
        "kcal_per_ml": _rng(),
        "confidence": _NUM,
        "reasoning": {"type": "string"},
        "sources_used": {"type": "array", "items": {"type": "string"}},
    },
}

VARIANTS = ("name_only", "name_volume", "name_crops")


def user_message(item: dict, variant: str = "name_only"):
    """item: dict(name, [id], [volume_ml], [crops: [paths]]). Content is the food name (+ volume if the variant asks) (+ crops). Nothing else."""
    text = f"Food: {item['name']}"
    if variant == "name_volume":
        if item.get("volume_ml") is None:
            raise ValueError("variant name_volume needs item['volume_ml']")
        text += f"\ncontext: measured volume {float(item['volume_ml']):g} mL"
    text += "\nReturn the JSON answer."
    if variant == "name_crops":
        blocks = [L.image_block(p) for p in item.get("crops") or []]
        return blocks + [{"type": "text", "text": text}]
    return text


# ------------------------------------------------------------------------------------------------------------------ parsing


def _num(x):
    if isinstance(x, bool):
        return None
    try:
        v = float(x)
    except (TypeError, ValueError):
        return None
    return v if v == v and abs(v) != float("inf") else None


def _strip_fence(t: str) -> str:
    t = t.strip()
    m = re.match(r"^```(?:json)?\s*(.*?)\s*```$", t, re.S)
    return m.group(1) if m else t


def validate_answer(a) -> list[str]:
    """list of hard errors (empty = usable). Nothing is repaired; soft problems go to answer warnings via warnings_of()."""
    if not isinstance(a, dict):
        return ["not an object"]
    err = []
    for f in ("strict_match", "table_row_unchanged"):
        if not isinstance(a.get(f), bool):
            err.append(f"{f} not bool")
    if a.get("weight_basis") not in ("mass", "volume"):
        err.append("weight_basis not mass/volume")
    comps = a.get("components")
    if not isinstance(comps, list):
        err.append("components not a list")
        comps = []
    if len(comps) > MAX_COMPONENTS:
        err.append(f"{len(comps)} components > {MAX_COMPONENTS}")
    for i, c in enumerate(comps):
        if not isinstance(c, dict):
            err.append(f"component {i} not an object")
            continue
        w = _num(c.get("weight"))
        if w is None or w <= 0:
            err.append(f"component {i} weight not positive")
    for f, pos in (("bulk_density_g_ml", True), ("kcal_per_100g", False), ("kcal_per_ml", False)):
        r = a.get(f)
        if not isinstance(r, dict) or _num(r.get("estimate")) is None:
            err.append(f"{f}.estimate missing")
        elif (_num(r["estimate"]) <= 0) if pos else (_num(r["estimate"]) < 0):
            err.append(f"{f}.estimate out of range")
    conf = _num(a.get("confidence"))
    if conf is None or not 0 <= conf <= 1:
        err.append("confidence not in [0,1]")
    return err


def warnings_of(a: dict) -> list[str]:
    w = []
    for f in ("bulk_density_g_ml", "kcal_per_100g", "kcal_per_ml"):
        r = a.get(f) or {}
        lo, est, hi = _num(r.get("low")), _num(r.get("estimate")), _num(r.get("high"))
        if lo is None or hi is None:
            w.append(f"{f} range missing")
        elif not lo <= est <= hi:
            w.append(f"{f} range not ordered (low {lo}, est {est}, high {hi})")
    if a.get("strict_match") and len(a.get("components") or []) != 1:
        w.append("strict_match with != 1 component")
    return w


def parse_answer(text: str) -> dict:
    """returns dict(valid, mode strict|tolerant|invalid, answer, errors, warnings). Invalid answers are reported, never repaired."""
    t = _strip_fence(text or "")
    mode, obj = "invalid", None
    try:
        obj = json.loads(t)
        mode = "strict"
    except (json.JSONDecodeError, ValueError):
        m = re.search(r"\{.*\}", text or "", re.S)               # same idea as eval.densagent_score.parse_answer
        if m:
            try:
                obj = json.loads(m.group(0))
                mode = "tolerant"
            except (json.JSONDecodeError, ValueError):
                obj = None
    if not isinstance(obj, dict):
        return dict(valid=False, mode="invalid", answer=None, errors=["no JSON object"], warnings=[])
    err = validate_answer(obj)
    return dict(valid=not err, mode=mode if not err else "invalid", answer=obj, errors=err, warnings=warnings_of(obj) if not err else [])


# ------------------------------------------------------------------------------------------------------------------ mixing math


def _norm(ws):
    s = sum(ws)
    if s <= 0:
        raise ValueError("weights must sum to a positive number")
    return [w / s for w in ws]


def _point(fr, d, k, basis):
    """(density g/mL, kcal/100g, kcal/mL) for fractions fr (sum 1)."""
    if basis == "mass":
        k100 = sum(f * ki for f, ki in zip(fr, k))
        dens = 1.0 / sum(f / di for f, di in zip(fr, d))
        return dens, k100, k100 * dens / 100.0
    if basis == "volume":
        dens = sum(f * di for f, di in zip(fr, d))
        kml = sum(f * di * ki for f, di, ki in zip(fr, d, k)) / 100.0
        return dens, 100.0 * kml / dens, kml
    raise ValueError(f"basis must be 'mass' or 'volume', got {basis!r}")


def combine(components: list[dict], basis: str) -> dict:
    """components: dicts with w, d (g/mL), k (kcal/100 g) and optional d_lo, d_hi, k_lo, k_hi. Returns density, kcal100, kcal_ml and *_lo / *_hi
    (corner enumeration, defaults d +-20 %, k +-10 %; see module docstring)."""
    if not components:
        raise ValueError("no components")
    fr = _norm([c["w"] for c in components])
    d = [c["d"] for c in components]
    k = [c["k"] for c in components]
    dens, k100, kml = _point(fr, d, k, basis)
    bounds = []
    for c in components:
        bounds.append(((c.get("d_lo") if c.get("d_lo") is not None else c["d"] * (1 - D_REL), c.get("d_hi") if c.get("d_hi") is not None else c["d"] * (1 + D_REL)),
                       (c.get("k_lo") if c.get("k_lo") is not None else c["k"] * (1 - K_REL), c.get("k_hi") if c.get("k_hi") is not None else c["k"] * (1 + K_REL))))
    lo = [float("inf")] * 3
    hi = [float("-inf")] * 3
    for pick in itertools.product(*[[(a, b) for a in dd for b in kk] for dd, kk in bounds]):
        r = _point(fr, [p[0] for p in pick], [p[1] for p in pick], basis)
        lo = [min(x, y) for x, y in zip(lo, r)]
        hi = [max(x, y) for x, y in zip(hi, r)]
    return dict(density=dens, kcal100=k100, kcal_ml=kml, density_lo=lo[0], density_hi=hi[0], kcal100_lo=lo[1], kcal100_hi=hi[1], kcal_ml_lo=lo[2], kcal_ml_hi=hi[2],
                fractions=fr, basis=basis)


def convert_basis(weights: list[float], densities: list[float], from_basis: str, to_basis: str) -> list[float]:
    """convert normalised fractions between mass and volume bases: v_i = (m_i/d_i)/sum(m_j/d_j); m_i = v_i d_i / sum(v_j d_j)."""
    fr = _norm(weights)
    if from_basis == to_basis:
        return fr
    if from_basis == "mass" and to_basis == "volume":
        v = [f / d for f, d in zip(fr, densities)]
    elif from_basis == "volume" and to_basis == "mass":
        v = [f * d for f, d in zip(fr, densities)]
    else:
        raise ValueError("basis must be mass/volume")
    return _norm(v)


# ------------------------------------------------------------------------------------------------------------------ resolve


def resolve(answer: dict, toolbox) -> dict:
    """Replace the model's component numbers by table values where the cited code / row exists, keep the model's own beside them (model_est), combine.
    Component value sources: kcal/100g from the cited FNDDS code (else the kcal_ml_row, else the model's number, flagged); density from the cited density row
    (else the FNDDS household-measure density of the code when density_source is fndds_cup, else the kcal_ml_row, else the model's number, flagged).
    Returns dict(density, kcal100, kcal_ml, lo/hi, components, unresolved_components, fully_resolved, model_est)."""
    basis = answer["weight_basis"]
    comps_out, comb_in, unresolved = [], [], []
    for c in answer.get("components") or []:
        code_row = toolbox.lookup_code(c.get("fndds_code"))
        kml_row = toolbox.lookup_kcal_ml(c.get("kcal_ml_row"))
        dens_row = toolbox.lookup_density(c.get("density_source"), c.get("density_row"))
        k, ksrc = None, None
        if code_row and code_row.get("kcal") is not None:
            k, ksrc = code_row["kcal"], f"fndds:{code_row['code']}"
        elif kml_row and kml_row.get("kcal100") is not None:
            k, ksrc = kml_row["kcal100"], f"kcal_ml_table:{kml_row['code'] or kml_row['description']}"
        d, dsrc = None, None
        if dens_row:
            d, dsrc = dens_row["g_ml"], f"{dens_row['source']}:{dens_row['name']}"
        elif code_row and c.get("density_source") == "fndds_cup" and code_row.get("household_measure_density"):
            d, dsrc = code_row["household_measure_density"]["g_ml"], f"fndds_cup:{code_row['code']}"
        elif kml_row and kml_row.get("dens") is not None:
            d, dsrc = kml_row["dens"], f"kcal_ml_table:{kml_row['code'] or kml_row['description']}"
        est_d, est_k = _num(c.get("est_bulk_density_g_ml")), _num(c.get("est_kcal_per_100g"))
        miss = []
        if k is None:
            k, ksrc = est_k, "model"
            miss.append("kcal")
        if d is None:
            d, dsrc = est_d, "model"
            miss.append("density")
        out = dict(name=c.get("name"), weight=c.get("weight"), kcal100=k, kcal_src=ksrc, density=d, density_src=dsrc,
                   model_est=dict(density=est_d, kcal100=est_k), unresolved=miss)
        comps_out.append(out)
        if miss:
            unresolved.append(dict(name=c.get("name"), missing=miss, cited=dict(fndds_code=c.get("fndds_code"), density_source=c.get("density_source"),
                                                                                    density_row=c.get("density_row"), kcal_ml_row=c.get("kcal_ml_row"))))
        if k is not None and d is not None and d > 0:
            comb_in.append(dict(w=float(c["weight"]), d=d, k=k))
        else:
            out["dropped"] = True
    mdl = dict(density=(answer["bulk_density_g_ml"] or {}), kcal100=(answer["kcal_per_100g"] or {}), kcal_ml=(answer["kcal_per_ml"] or {}))
    res = dict(components=comps_out, unresolved_components=unresolved, basis=basis, model_est=mdl, strict_match=answer.get("strict_match"),
               table_row_unchanged=answer.get("table_row_unchanged"), confidence=_num(answer.get("confidence")))
    if comb_in and len(comb_in) == len(comps_out):
        cb = combine(comb_in, basis)
        rng = {}
        for key, mk in (("density", "density"), ("kcal100", "kcal100"), ("kcal_ml", "kcal_ml")):
            lo, hi = cb[f"{key}_lo"], cb[f"{key}_hi"]
            ml, mh = _num(mdl[mk].get("low")), _num(mdl[mk].get("high"))
            rng[f"{key}_lo"] = min(lo, ml) if ml is not None else lo
            rng[f"{key}_hi"] = max(hi, mh) if mh is not None else hi
        res.update(density=cb["density"], kcal100=cb["kcal100"], kcal_ml=cb["kcal_ml"], source="table_composite", fully_resolved=not unresolved, **rng)
    else:
        # nothing usable to combine (no components, or a component with neither table row nor model number): fall back to the model's own composite,
        # flagged, so the downstream scorer can count it (never silently presented as table-derived)
        e = lambda k: _num((mdl[k] or {}).get("estimate"))                    # noqa: E731
        res.update(density=e("density"), kcal100=e("kcal100"), kcal_ml=e("kcal_ml"), source="model_only", fully_resolved=False,
                   density_lo=_num(mdl["density"].get("low")), density_hi=_num(mdl["density"].get("high")), kcal100_lo=_num(mdl["kcal100"].get("low")),
                   kcal100_hi=_num(mdl["kcal100"].get("high")), kcal_ml_lo=_num(mdl["kcal_ml"].get("low")), kcal_ml_hi=_num(mdl["kcal_ml"].get("high")))
    return res


# ------------------------------------------------------------------------------------------------------------------ runner


def norm_name(n: str) -> str:
    return re.sub(r"\s+", " ", n.strip().lower())


def read_names(path: str | Path) -> list[dict]:
    """names file: one name per line, optional TAB volume_ml; blank lines / # comments skipped; unique by normalised name (first wins)."""
    seen, items = set(), []
    for line in Path(path).read_text().splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        parts = line.split("\t")
        nm = parts[0].strip()
        if norm_name(nm) in seen:
            continue
        seen.add(norm_name(nm))
        it = dict(name=nm, id=norm_name(nm))
        if len(parts) > 1 and _num(parts[1]) is not None:
            it["volume_ml"] = _num(parts[1])
        items.append(it)
    return items


def run_items(items: list[dict], client: L.LLMClient, toolbox, out_jsonl: str | Path, variant: str = "name_only", limit: int | None = None, max_turns: int = 12,
              max_tokens: int = 16000, structured: bool = True, force: bool = False) -> dict:
    """one request per UNIQUE name (per item id for name_crops). Writes one JSON line per item; skips ids already in out_jsonl unless force."""
    if variant not in VARIANTS:
        raise ValueError(f"variant must be one of {VARIANTS}")
    out_jsonl = Path(out_jsonl)
    out_jsonl.parent.mkdir(parents=True, exist_ok=True)
    done = set()
    if out_jsonl.exists() and not force:
        done = {json.loads(l)["uid"] for l in out_jsonl.read_text().splitlines() if l.strip()}
    todo, seen = [], set()
    for it in items:
        uid = it["id"] if variant == "name_crops" else norm_name(it["name"])
        if uid in seen or uid in done:
            continue
        seen.add(uid)
        todo.append((uid, it))
    if limit is not None:
        todo = todo[:limit]
    tools = toolbox.tool_defs()
    summ = dict(n=0, valid=0, invalid=0, tolerant=0, refusal=0, truncated=0, max_turns=0, cost_usd=0.0, tool_calls=0, model_only=0)
    with open(out_jsonl, "a") as fo:
        for uid, it in todo:
            r = L.run_agent(client, SYSTEM, tools, toolbox, user_message(it, variant), ANSWER_SCHEMA if structured else None, max_turns=max_turns,
                            max_tokens=max_tokens, tag=f"p6:{variant}:{uid}")
            p = parse_answer(r["text"]) if r["status"] == "ok" else dict(valid=False, mode="invalid", answer=None, errors=[f"status {r['status']}"], warnings=[])
            resolved = resolve(p["answer"], toolbox) if p["valid"] else None
            rec = dict(uid=uid, name=it["name"], variant=variant, model=client.backend.model, effort=getattr(client.backend, "effort", None), status=r["status"],
                       valid=p["valid"], parse_mode=p["mode"], errors=p["errors"], warnings=p["warnings"], answer=p["answer"], resolved=resolved,
                       raw_text=None if p["valid"] else r["text"], n_tool_calls=len(r["tool_calls"]), tool_calls=r["tool_calls"], n_turns=r["n_turns"],
                       cached_turns=r["cached_turns"], usage=r["usage"], cost_usd=r["cost_usd"], sampling=L.SAMPLING_NOTE)
            fo.write(json.dumps(rec, ensure_ascii=False) + "\n")
            fo.flush()
            summ["n"] += 1
            summ["valid"] += p["valid"]
            summ["invalid"] += not p["valid"]
            summ["tolerant"] += p["mode"] == "tolerant"
            summ["refusal"] += r["status"] == "refusal"
            summ["truncated"] += r["status"] == "max_tokens"
            summ["max_turns"] += r["status"] == "max_turns"
            summ["cost_usd"] += r["cost_usd"]
            summ["tool_calls"] += len(r["tool_calls"])
            summ["model_only"] += bool(resolved and resolved["source"] == "model_only")
    summ["skipped_existing"] = len(done)
    return summ


def make_backend(a):
    """--backend openai (primary, key from env / /home/nate/Desktop/openai.env) | anthropic (built, unused: no key). Offline replay never needs a key."""
    if a.backend == "openai":
        return L.OpenAIResponsesBackend(model=a.model, effort=a.effort, api_key="offline" if a.offline else None)
    if a.offline:
        return L.AnthropicBackend(model=a.model, effort=a.effort)               # never contacted: offline cache misses raise
    return L.AnthropicBackend(model=a.model, effort=a.effort, key=L.load_key())


def cmd_run(a) -> int:
    items = read_names(a.names)
    backend = make_backend(a)
    client = L.LLMClient(backend, cache_dir=a.cache, offline=a.offline, max_usd=a.max_usd)
    tb = L.ToolBox(a.data, a.kcalml)
    s = run_items(items, client, tb, a.out, variant=a.variant, limit=a.limit, max_turns=a.max_turns, structured=not a.no_schema, force=a.force)
    print(json.dumps(s))
    print(f"ledger total ${client.spend():.4f}; invalid answers: {s['invalid']} of {s['n']} (reported, never repaired)")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="kcalpath P6 composite construction")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("run")
    p.add_argument("--names", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--backend", default="openai", choices=["openai", "anthropic"])
    p.add_argument("--model", default="gpt-6.1-terra")
    p.add_argument("--effort", default="medium", help="openai reasoning_effort / anthropic output_config.effort")
    p.add_argument("--variant", default="name_only", choices=VARIANTS)
    p.add_argument("--limit", type=int)
    p.add_argument("--offline", action="store_true")
    p.add_argument("--force", action="store_true")
    p.add_argument("--no-schema", action="store_true", help="do not send output_config.format; parse the final text JSON instead")
    p.add_argument("--max-turns", type=int, default=12)
    p.add_argument("--max-usd", type=float, default=L.DEFAULT_MAX_USD)
    p.add_argument("--cache", default=str(L.DEFAULT_CACHE))
    p.add_argument("--data", default="/tmp/densagent_run/data")
    p.add_argument("--kcalml", default="/tmp/kcalpath/kcal_per_ml.csv")
    a = ap.parse_args(argv)
    return cmd_run(a)


if __name__ == "__main__":
    sys.exit(main())
