"""Zero-shot agentic food step (results/agentic_food/PREREG.md). Arms: P0 = current pipeline (VLM name, L1), C1 = GPT step grounded in the density chart.

    cd pipeline && python -m eval.agentic_food dry  CROPS_DIR [--split tune|test]       # build requests, offline token / cost estimate, no API call
    cd pipeline && python -m eval.agentic_food pilot CROPS_DIR OUT.json --models M1,M2  # fixed 6-item TUNE pilot, synchronous Responses API
Key: OPENAI_API_KEY from the repo .env (never printed). Only MF3D crops, geometry numbers and chart rows are sent.
Kind rules stay in foodscan.density_table (estimate_mass); the model only picks a chart row / adjusts its density / names a kind.
"""
from __future__ import annotations

import argparse
import base64
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from eval import food_matching as fm                      # noqa: E402
from eval.mass_budget import carved_mass_volume           # noqa: E402
from eval.user_hints import e1                            # noqa: E402
from foodscan import density_table as dt                  # noqa: E402
from foodscan import matching as M                        # noqa: E402
from foodscan import nutrition as N                       # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
UH = ROOT / "results" / "user_hints" / "naming"
PRICE = {"in": 10.0, "out": 40.0}        # $/MTok: UNKNOWN for the gpt-6.x models, deliberately conservative; batch = half
N_VIEWS, K_FN, K_DN, MAX_FN, MAX_DN = 3, 3, 3, 10, 8
KINDS = ["solid", "pile", "piece", "single", "topping", "leaf"]          # "single" added (whole item, pipeline's solid-material rule)
KIND_MAP = {"piece": "pieces"}
PILOT_N = 6

SCHEMA = {"type": "object", "additionalProperties": False, "required": [
    "name", "differs_from_vlm", "is_composite", "components", "fndds_id", "density_id", "adjusted_density_g_ml", "density_reason", "kind", "confidence", "questions"],
    "properties": {
        "name": {"type": "string"}, "differs_from_vlm": {"type": "boolean"}, "is_composite": {"type": "boolean"},
        "components": {"type": "array", "items": {"type": "object", "additionalProperties": False, "required": ["name", "mass_fraction", "fndds_id"],
                                                  "properties": {"name": {"type": "string"}, "mass_fraction": {"type": "number"}, "fndds_id": {"type": "string"}}}},
        "fndds_id": {"type": "string"}, "density_id": {"type": "string"},
        "adjusted_density_g_ml": {"type": ["number", "null"]}, "density_reason": {"type": "string"},
        "kind": {"type": "string", "enum": KINDS}, "confidence": {"type": "number"},
        "questions": {"type": "array", "items": {"type": "string"}}}}

SYSTEM = (
    "You identify one food item from crops of a 3D scan and ground its nutrition and density in a reference chart. Rules: "
    "(1) Anchor on the chart. Choose the FNDDS entry (kcal per 100 g) and the bulk-density row that best describe the item; use their values as they are. "
    "(2) Set adjusted_density_g_ml only when you can state a visual or physical reason (cooking state, packing, raw vs cooked, whole vs cut-up, air gaps) "
    "that the chosen row's value is wrong for THIS item; otherwise null. Put the reason in density_reason (one line). "
    "(3) The 'VLM name' is a small vision model's guess and is wrong about 40% of the time; name the item yourself, and set differs_from_vlm true when your name differs. "
    "(4) fndds_id and density_id must be ids from the lists (F1.., D1..) or \"none\". Candidates came from several names the VLM considered, so the right entry may belong to another name. "
    "(5) kind: solid = one compact body measured as a bulk volume, pile = loose heap / cut-up / grains / mashed, piece = several distinct pieces, single = one whole item "
    "(apple, egg, potato), topping = sauce or thin layer, leaf = leafy greens. Our code turns volume into mass with its own kind rules; do not compute mass. "
    "(6) If the item is a visibly mixed dish, set is_composite true and list components with mass_fraction summing to 1 and a fndds_id each (else an empty list). "
    "(7) questions: at most 2 short questions you would ask the user if uncertain (confidence below 0.6), else an empty list. confidence is 0 to 1 for the name.")


def keys(split: str) -> list[str]:
    return (fm.OUT / f"{split}_keys.txt").read_text().splitlines()


def signals(key: str, split: str) -> dict:
    return json.loads((UH / ("signals_dev" if split == "tune" else "signals_heldout") / f"{key}.json").read_text())


def alt_names(rec: dict, sig: dict) -> tuple[list[str], str]:
    """stored VLM top-1 first, then its sampled alternatives (signals 'cands'[:n_samp_cands]); generic words dropped."""
    out = [rec["name_v"]]
    for n in sig.get("cands", [])[: sig.get("n_samp_cands", 5)]:
        if n not in out and e1.eff(n) != "food":
            out.append(n)
    container = (sig["h0"]["items"] or [{}])[0].get("container", "unknown")
    return out[:4], container


def candidates(names: list[str], mf: int = MAX_FN, md: int = MAX_DN) -> dict:
    M.set_level("L1")
    fn, dn = {}, {}
    for n in names:
        if e1.eff(n) == "food":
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


def user_text(rec: dict, names: list[str], container: str, c: dict) -> str:
    fill = rec["carved"] / max(rec["fp"] * rec["hh"] / 10.0, 1e-6)
    f = "\n".join(f"{x['id']}) {x['desc']}: {x['kcal100']:.0f} kcal/100 g (from name '{x['via']}')" for x in c["fn"]) or "(none)"
    d = "\n".join(f"{x['id']}) {x['food']} [kind {x['kind']}]: bulk {x['bulk']:.2f} g/mL" + (f", solid material {x['material']:.2f} g/mL" if x["material"] else "")
                  + f" (from name '{x['via']}')" for x in c["dn"]) or "(none)"
    return (f"Crops: {N_VIEWS} views of the item (cropped around it).\nMeasured by the scan: volume {rec['carved']:.0f} mL, height {rec['hh'] / 10:.1f} cm, "
            f"footprint {rec['fp']:.0f} cm2, fill ratio volume/(footprint x height) {fill:.2f}, container guess from the VLM: {container}.\n"
            f"VLM name (top-1): \"{names[0]}\". Other names the VLM sampled: {', '.join(names[1:]) or '(none)'}.\n"
            f"FNDDS candidates (listed best-first for the VLM name):\n{f}\nDensity-chart candidates:\n{d}")


def crops(cdir: Path, key: str) -> list[Path]:
    return [p for p in (cdir / f"{key}_{i}.jpg" for i in range(N_VIEWS)) if p.exists()]


def build(rec: dict, split: str, cdir: Path) -> dict:
    sig = signals(rec["key"], split)
    names, container = alt_names(rec, sig)
    c = candidates(names)
    return dict(key=rec["key"], names=names, container=container, cands=c, text=user_text(rec, names, container, c), images=[str(p) for p in crops(cdir, rec["key"])])


def payload(model: str, b: dict, effort: str = "medium") -> dict:
    content = [{"type": "input_image", "image_url": "data:image/jpeg;base64," + base64.b64encode(Path(p).read_bytes()).decode(), "detail": "low"} for p in b["images"]]
    content.append({"type": "input_text", "text": b["text"]})
    return dict(model=model, instructions=SYSTEM, input=[{"role": "user", "content": content}], max_output_tokens=6000, reasoning={"effort": effort},
                text={"format": {"type": "json_schema", "name": "food_step", "strict": True, "schema": SCHEMA}})


# ---------------------------------------------------------------- pricing (our code owns the kind rules)
def price(rec: dict, b: dict, a: dict | None, vol: float, variant: int = 1, ignore_override: bool = False) -> dict:
    """C1 mass (g) and kcal at volume `vol`; a=None or unusable answer -> P0 (pipeline) values. Returns mass, kcal, used ('C1'|'P0'), kind, kcal100, override.
    variant 1: kind = the model's kind. variant 2: kind = the pipeline's own infer_kind(final name) unless the model gives kind_override (ignored if ignore_override)."""
    n0 = e1.eff(rec["name_v"])
    from eval.mass_budget import mass_for
    p0m = mass_for(n0, vol, rec["fp"], rec["hh"])["mass_g"]
    per0 = N.generic_per100g() if n0 == "food" else (N.local_per100g(n0) or N.generic_per100g())
    out = dict(mass=p0m, kcal=p0m * per0["kcal"] / 100, used="P0", kind=dt.infer_kind(n0, None)[0], kcal100=per0["kcal"], override=None)
    if not a:
        return out
    fn = {x["id"]: x for x in b["cands"]["fn"]}
    dn = {x["id"]: x for x in b["cands"]["dn"]}
    row = dn.get(a["density_id"])
    k100 = None
    if a["is_composite"] and a["components"]:
        s = sum(max(c["mass_fraction"], 0) for c in a["components"]) or 1.0
        ks = [(max(c["mass_fraction"], 0) / s, fn[c["fndds_id"]]["kcal100"]) for c in a["components"] if c["fndds_id"] in fn]
        w = sum(x for x, _ in ks)
        k100 = sum(x * k for x, k in ks) / w if w > 0.5 else None
    if k100 is None and a["fndds_id"] in fn:
        k100 = fn[a["fndds_id"]]["kcal100"]
    if row is None or k100 is None:                          # no usable chart pick: keep P0 (counted as fallback)
        return out
    override = None
    if variant == 2:
        kind = dt.infer_kind(e1.eff(a["name"]), None)[0]
        ko = a.get("kind_override")
        if ko and not ignore_override and KIND_MAP.get(ko, ko) != kind:
            override, kind = (kind, KIND_MAP.get(ko, ko), a.get("kind_override_reason", "")), KIND_MAP.get(ko, ko)
    else:
        kind = KIND_MAP.get(a["kind"], a["kind"])
    vm = carved_mass_volume(vol, kind)
    m = dt.estimate_mass(row["food"], kind, vm, rec["fp"], rec["hh"])["mass_g"]
    adj = a.get("adjusted_bulk_g_ml") if variant == 2 else a.get("adjusted_density_g_ml")
    if adj and row["bulk"] > 0:
        m *= min(max(adj / row["bulk"], 0.5), 2.0)             # the model's adjustment as a ratio to the chosen row's bulk, clipped to x0.5..x2
    return dict(mass=m, kcal=m * k100 / 100, used="C1", kind=kind, kcal100=k100, override=override)


def errs(rec: dict, b: dict, a: dict | None, variant: int = 1, ignore_override: bool = False) -> dict:
    p = price(rec, b, a, rec["carved"], variant, ignore_override)
    pv = price(rec, b, a, rec["V"], variant, ignore_override)
    return dict(used=p["used"], kind=p["kind"], mass_g=p["mass"], kcal=p["kcal"], mass_ape=100 * abs(p["mass"] / rec["w"] - 1), kcal_ape=100 * abs(p["kcal"] / rec["kcal"] - 1),
                dens_ape_V=100 * abs(pv["mass"] / rec["w"] - 1), kcal100=p["kcal100"], override=p["override"])


def name_only(rec: dict, name: str) -> dict:
    """Diagnostic N1: the model's name through the unchanged pipeline (lookup, kind rules), no chart pick."""
    from eval.mass_budget import mass_for
    n = e1.eff(name)
    m, mv = mass_for(n, rec["carved"], rec["fp"], rec["hh"])["mass_g"], mass_for(n, rec["V"], rec["fp"], rec["hh"])["mass_g"]
    per = N.generic_per100g() if n == "food" else (N.local_per100g(n) or N.generic_per100g())
    return dict(mass_ape=100 * abs(m / rec["w"] - 1), kcal_ape=100 * abs(m * per["kcal"] / 100 / rec["kcal"] - 1), dens_ape_V=100 * abs(mv / rec["w"] - 1), kcal100=per["kcal"])


# ---------------------------------------------------------------- variant 2: two calls per item (name from images, then chart pick from the union)
SYSTEM1 = ("You identify one food item from crops of a 3D scan. Name it with a short, specific, generic food name as in a nutrition table "
           "(e.g. 'avocado', 'applesauce', 'chicken breast, grilled'), from the images and the measured size only. Name the food, not its portion or shape: no words like half, slice, piece, bowl. confidence is 0 to 1.")
SCHEMA1 = {"type": "object", "additionalProperties": False, "required": ["name", "confidence"],
           "properties": {"name": {"type": "string"}, "confidence": {"type": "number"}}}
SCHEMA2 = {"type": "object", "additionalProperties": False, "required": [
    "name", "differs_from_vlm", "is_composite", "components", "fndds_id", "density_id", "adjusted_bulk_g_ml", "density_reason", "kind_override",
    "kind_override_reason", "confidence", "questions"], "properties": {
        "name": {"type": "string"}, "differs_from_vlm": {"type": "boolean"}, "is_composite": {"type": "boolean"},
        "components": SCHEMA["properties"]["components"], "fndds_id": {"type": "string"}, "density_id": {"type": "string"},
        "adjusted_bulk_g_ml": {"type": ["number", "null"]}, "density_reason": {"type": "string"},
        "kind_override": {"type": ["string", "null"], "enum": KINDS + [None]}, "kind_override_reason": {"type": "string"},
        "confidence": {"type": "number"}, "questions": SCHEMA["properties"]["questions"]}}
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
    return [{"type": "input_image", "image_url": "data:image/jpeg;base64," + base64.b64encode(Path(p).read_bytes()).decode(), "detail": "low"} for p in images]


def geom_text(rec: dict, container: str | None = None) -> str:
    fill = rec["carved"] / max(rec["fp"] * rec["hh"] / 10.0, 1e-6)
    return (f"Crops: {N_VIEWS} views of the item (cropped around it).\nMeasured by the scan: volume {rec['carved']:.0f} mL, height {rec['hh'] / 10:.1f} cm, "
            f"footprint {rec['fp']:.0f} cm2, fill ratio volume/(footprint x height) {fill:.2f}." + (f" Container guess from the VLM: {container}." if container else ""))


def payload_s1(model: str, rec: dict, images: list, effort: str = "medium") -> dict:
    return dict(model=model, instructions=SYSTEM1, input=[{"role": "user", "content": _img_content(images) + [{"type": "input_text", "text": geom_text(rec)}]}],
                max_output_tokens=4000, reasoning={"effort": effort}, text={"format": {"type": "json_schema", "name": "food_name", "strict": True, "schema": SCHEMA1}})


def build2(rec: dict, split: str, cdir: Path, own_name: str) -> dict:
    sig = signals(rec["key"], split)
    vn, container = alt_names(rec, sig)
    names = [own_name] + [n for n in vn if n.lower() != own_name.lower()]
    c = candidates(names, 12, 9)
    txt = (geom_text(rec, container) + f"\nYour earlier name: \"{own_name}\". VLM name (top-1): \"{vn[0]}\". Other names the VLM sampled: {', '.join(vn[1:]) or '(none)'}.\n"
           f"Name the pipeline's rules would give '{own_name}': kind '{dt.infer_kind(e1.eff(own_name), None)[0]}'.\n"
           + "FNDDS candidates (listed first for your earlier name):\n" + ("\n".join(f"{x['id']}) {x['desc']}: {x['kcal100']:.0f} kcal/100 g (from name '{x['via']}')" for x in c["fn"]) or "(none)")
           + "\nDensity-chart candidates (bulk density as served):\n" + ("\n".join(f"{x['id']}) {x['food']}: bulk {x['bulk']:.2f} g/mL (from name '{x['via']}')" for x in c["dn"]) or "(none)"))
    return dict(key=rec["key"], names=names, vlm_names=vn, container=container, cands=c, text=txt, images=[str(p) for p in crops(cdir, rec["key"])])


def payload_s2(model: str, b: dict, effort: str = "medium") -> dict:
    return dict(model=model, instructions=SYSTEM2, input=[{"role": "user", "content": _img_content(b["images"]) + [{"type": "input_text", "text": b["text"]}]}],
                max_output_tokens=6000, reasoning={"effort": effort}, text={"format": {"type": "json_schema", "name": "food_step", "strict": True, "schema": SCHEMA2}})


def cost(u, scale: float = 1.0) -> float:
    return scale * (u["in"] * PRICE["in"] + u["out"] * PRICE["out"]) / 1e6


def client():
    from dotenv import load_dotenv
    from openai import OpenAI
    load_dotenv(ROOT / ".env")
    return OpenAI()


RUNS = ROOT / "results" / "agentic_food" / "runs"


def run_requests(cl, reqs: dict, tag: str, batch: bool = True, wait_s: int = 3000) -> dict:
    """custom_id -> payload. Batch API (half price) with a sync fallback for what is not done after wait_s. Returns id -> {text, usage, status, mode}.
    Raw results are cached in RUNS/<tag>.json (re-running skips done ids)."""
    import time
    RUNS.mkdir(parents=True, exist_ok=True)
    f = RUNS / f"{tag}.json"
    res = json.loads(f.read_text()) if f.exists() else {}
    todo = {k: v for k, v in reqs.items() if k not in res}
    if todo and batch:
        try:
            tmp = RUNS / f"{tag}.batch_in.jsonl"
            tmp.write_text("\n".join(json.dumps({"custom_id": k, "method": "POST", "url": "/v1/responses", "body": v}) for k, v in todo.items()))
            fid = cl.files.create(file=open(tmp, "rb"), purpose="batch").id
            bt = cl.batches.create(input_file_id=fid, endpoint="/v1/responses", completion_window="24h")
            print(tag, "batch", bt.id, len(todo), flush=True)
            t0 = time.time()
            while time.time() - t0 < wait_s:
                bt = cl.batches.retrieve(bt.id)
                if bt.status in ("completed", "failed", "expired", "cancelled"):
                    break
                time.sleep(30)
            if bt.status not in ("completed", "failed", "expired", "cancelled"):
                cl.batches.cancel(bt.id)
                for _ in range(40):
                    bt = cl.batches.retrieve(bt.id)
                    if bt.status in ("completed", "cancelled", "expired", "failed"):
                        break
                    time.sleep(15)
            for fid2 in (bt.output_file_id, getattr(bt, "error_file_id", None)):
                if not fid2:
                    continue
                for line in cl.files.content(fid2).text.splitlines():
                    o = json.loads(line)
                    body = (o.get("response") or {}).get("body") or {}
                    if o.get("response", {}).get("status_code") == 200 and body.get("status") == "completed":
                        txt = next((c["text"] for it in body["output"] if it["type"] == "message" for c in it["content"] if c["type"] == "output_text"), None)
                        u = body["usage"]
                        res[o["custom_id"]] = dict(text=txt, usage={"in": u["input_tokens"], "out": u["output_tokens"]}, status="completed", mode="batch")
            tmp.unlink(missing_ok=True)
            f.write_text(json.dumps(res))
            print(tag, "batch status", bt.status, "done", len(res), flush=True)
        except Exception as e:                                  # noqa: BLE001
            print(tag, "batch failed:", str(e)[:200], flush=True)
    todo = {k: v for k, v in reqs.items() if k not in res}
    if todo:
        from concurrent.futures import ThreadPoolExecutor

        def one(kv):
            r = cl.responses.create(**kv[1])
            return kv[0], dict(text=r.output_text, usage={"in": r.usage.input_tokens, "out": r.usage.output_tokens}, status=r.status, mode="sync")
        with ThreadPoolExecutor(8) as ex:
            for k, v in ex.map(one, todo.items()):
                res[k] = v
        f.write_text(json.dumps(res))
        print(tag, "sync", len(todo), flush=True)
    return res


def run_split(a):
    cl = client()
    split = a.split
    recs = fm.records(split)
    for m in a.models.split(","):
        v = a.variant
        tag = f"v{v}_{m}_{split}_{a.effort}"
        if v == 1:
            B = {r["key"]: build(r, split, a.crops) for r in recs}
            r2 = run_requests(cl, {k: payload(m, b, a.effort) for k, b in B.items()}, tag + "_s2", not a.sync)
        else:
            imgs = {r["key"]: [str(p) for p in crops(a.crops, r["key"])] for r in recs}
            r1 = run_requests(cl, {r["key"]: payload_s1(m, r, imgs[r["key"]], a.effort) for r in recs}, tag + "_s1", not a.sync)
            own = {k: (json.loads(x["text"])["name"] if x.get("text") else None) for k, x in r1.items()}
            B = {r["key"]: build2(r, split, a.crops, own[r["key"]] or r["name_v"]) for r in recs}
            r2 = run_requests(cl, {k: payload_s2(m, b, a.effort) for k, b in B.items()}, tag + "_s2", not a.sync)
            r2 = {k: dict(x, usage_s1=r1.get(k, {}).get("usage")) for k, x in r2.items()}
        (RUNS / f"{tag}_cands.json").write_text(json.dumps({k: dict(cands=b["cands"], text=b["text"], names=b["names"]) for k, b in B.items()}))
        u = {"in": 0, "out": 0}
        for k, x in r2.items():
            for uu in (x["usage"], x.get("usage_s1")):
                if uu:
                    u["in"] += uu["in"]; u["out"] += uu["out"]
        print(tag, "tokens", u, f"assumed cost ${cost(u, 0.5 if not a.sync else 1.0):.2f}", flush=True)


def load_config(split: str, variant: int, model: str, effort: str, cdir: Path):
    """per-record C1 / N1 / P0 rows for one config, from the cached raw outputs."""
    tag = f"v{variant}_{model}_{split}_{effort}"
    r2 = json.loads((RUNS / f"{tag}_s2.json").read_text())
    cj = json.loads((RUNS / f"{tag}_cands.json").read_text())
    s1f = RUNS / f"{tag}_s1.json"
    if s1f.exists():
        s1 = json.loads(s1f.read_text())
        r2 = {k: dict(x, usage_s1=s1.get(k, {}).get("usage")) for k, x in r2.items()}
    rows = {}
    for rec in fm.records(split):
        k = rec["key"]
        x, c = r2.get(k), cj.get(k)
        ans = None
        if x and x.get("text"):
            try:
                ans = json.loads(x["text"])
            except Exception:                               # noqa: BLE001
                ans = None
        b = dict(cands=c["cands"]) if c else dict(cands=dict(fn=[], dn=[]))
        tgt = N.fndds_by_code(int(rec["fndds"])) if rec["fndds"] else None
        base = errs(rec, b, None)
        e = errs(rec, b, ans, variant)
        e2 = errs(rec, b, ans, variant, ignore_override=True)
        nm = (ans or {}).get("name", rec["name_v"]) if e["used"] == "C1" else rec["name_v"]
        code = None
        if e["used"] == "C1":
            fnm = {y["id"]: y for y in b["cands"]["fn"]}
            code = (fnm.get(ans["fndds_id"]) or {}).get("code")
        else:
            rr = N.fndds_ranked(e1.eff(rec["name_v"]), 1) if e1.eff(rec["name_v"]) != "food" else []
            code = rr[0]["code"] if rr else None
        top1 = float(code is not None and str(code) == str(int(rec["fndds"]))) if rec["fndds"] else float("nan")
        p0name = rec["name_v"]
        rows[k] = dict(rec=rec, ans=ans, usage=x, c1=e, c1_nokind=e2, p0=base, name=nm, name_ok=float(e1.name_ok(rec, nm)), p0_name_ok=float(e1.name_ok(rec, p0name)), top1=top1,
                       kape=100 * abs(e["kcal100"] / tgt["kcal"] - 1) if tgt else float("nan"), p0_kape=100 * abs(base["kcal100"] / tgt["kcal"] - 1) if tgt else float("nan"),
                       n1=name_only(rec, (ans or {}).get("name", rec["name_v"])), cat=rec["cat"].lower(), noise=rec["noise"])
        rr0 = N.fndds_ranked(e1.eff(p0name), 1) if e1.eff(p0name) != "food" else []
        rows[k]["p0_top1"] = float(bool(rr0) and tgt is not None and str(rr0[0]["code"]) == str(int(rec["fndds"]))) if tgt else float("nan")
    return rows


def _st(v):
    import numpy as np
    v = np.asarray([x for x in v if x == x], float)
    return f"{np.median(v):.1f} / {np.mean(v):.1f} / {np.percentile(v, 90):.1f}" if len(v) else "n/a"


def report(rows: dict, label: str) -> list[str]:
    """markdown rows for one config vs P0 with paired category-cluster bootstrap CIs (arm minus P0, points)."""
    import numpy as np
    ks = sorted(rows)
    R = [rows[k] for k in ks]
    cats = [r["cat"] for r in R]
    ok = [i for i, r in enumerate(R) if not r["noise"]]

    def d(f, g, idx=None, stat=np.median):
        idx = list(range(len(R))) if idx is None else idx
        a = [f(R[i]) for i in idx]; b = [g(R[i]) for i in idx]
        m = [i for i in range(len(a)) if a[i] == a[i] and b[i] == b[i]]
        x = fm.boot_diff([a[i] for i in m], [b[i] for i in m], [cats[idx[i]] for i in m], stat)
        return f"{x[0]:+.1f} [{x[1]:+.1f}, {x[2]:+.1f}]"
    n_c1 = sum(r["c1"]["used"] == "C1" for r in R)
    ov = [r for r in R if r["c1"].get("override")]
    out = [f"| {label} | {len(R)} / {n_c1} | {100 * np.mean([r['name_ok'] for r in R]):.1f} ({100 * np.mean([r['p0_name_ok'] for r in R]):.1f}) | "
           f"{100 * np.nanmean([r['top1'] for r in R]):.1f} ({100 * np.nanmean([r['p0_top1'] for r in R]):.1f}) | {_st([r['kape'] for r in R])} | {_st([R[i]['c1']['dens_ape_V'] for i in ok])} | "
           f"{_st([r['c1']['mass_ape'] for r in R])} | {_st([r['c1']['kcal_ape'] for r in R])} | "
           f"{d(lambda r: r['c1']['mass_ape'], lambda r: r['p0']['mass_ape'])} / {d(lambda r: r['c1']['kcal_ape'], lambda r: r['p0']['kcal_ape'])} | {len(ov)} |"]
    return out


def tune_score(rows: dict) -> float:
    import numpy as np
    v = [r["c1"]["kcal_ape"] for r in rows.values()]
    return float((np.median(v) + np.mean(v)) / 2)


def usage_cost(rows: dict, batch: bool) -> tuple[float, float]:
    tot = 0.0
    for r in rows.values():
        x = r["usage"] or {}
        for uu in (x.get("usage"), x.get("usage_s1")):
            if uu:
                tot += cost(uu)
    return tot * (0.5 if batch else 1.0), tot * (0.5 if batch else 1.0) / max(len(rows), 1)


def score_cmd(a):
    """python -m eval.agentic_food score SPLIT --configs v2:gpt-6.2-sol,v1:gpt-6.1-terra ..."""
    P0 = None
    lines = ["| config | n / C1 used | name acc % (P0) | FNDDS top-1 % (P0) | kcal/100 g APE med/mean/p90 | density APE @V med/mean/p90 | mass APE @stored V med/mean/p90 | kcal APE med/mean/p90 | diff vs P0 median mass / kcal [95% CI] | kind overrides |",
             "|---|---|---|---|---|---|---|---|---|---|"]
    out = {}
    for c in a.configs.split(","):
        v, m = c.split(":")
        rows = load_config(a.split, int(v[1]), m, a.effort, a.crops)
        out[c] = rows
        if P0 is None:
            P0 = rows
            R = list(rows.values())
            ok = [r for r in R if not r["noise"]]
            lines.insert(2, f"| P0 (VLM names, L1) | {len(R)} / - | {100 * sum(r['p0_name_ok'] for r in R) / len(R):.1f} | {100 * sum(r['p0_top1'] for r in R if r['p0_top1'] == r['p0_top1']) / sum(1 for r in R if r['p0_top1'] == r['p0_top1']):.1f} | "
                                  f"{_st([r['p0_kape'] for r in R])} | {_st([r['p0']['dens_ape_V'] for r in ok])} | {_st([r['p0']['mass_ape'] for r in R])} | {_st([r['p0']['kcal_ape'] for r in R])} | - | - |")
        lines += report(rows, c)
        lines += report({k: dict(r, c1=r["c1_nokind"]) for k, r in rows.items()}, c + " (diagnostic: GPT name + chart pick, pipeline kind, overrides ignored)")
        lines += report({k: dict(r, c1=dict(r["n1"], used="C1", override=None)) for k, r in rows.items()}, c + " (diagnostic N1: GPT name only through unchanged pipeline)")
        sc = tune_score(rows)
        cb, per = usage_cost(rows, not a.sync)
        lines.append(f"<!-- {c}: tune-score (median+mean)/2 kcal APE {sc:.2f}; cost ${cb:.2f} (${per:.4f}/item), assumed prices -->")
    print("\n".join(lines))
    if a.dump:
        json.dump({c: {k: {kk: vv for kk, vv in r.items() if kk != "rec"} | {"key": k} for k, r in rows.items()} for c, rows in out.items()}, open(a.dump, "w"), default=str)


def pilot(a):
    recs = {r["key"]: r for r in fm.records("tune")}
    pk = sorted(recs)[:PILOT_N]                                # fixed rule: first 6 TUNE keys by sorted id
    cl = client()
    rows, tot = [], {}
    for k in pk:
        rec, b = recs[k], build(recs[k], "tune", a.crops)
        base = errs(rec, b, None)
        for m in a.models.split(","):
            r = cl.responses.create(**payload(m, b, a.effort))
            u = dict(**{"in": r.usage.input_tokens, "out": r.usage.output_tokens})
            ans = None
            try:
                ans = json.loads(r.output_text)
            except Exception:                                  # noqa: BLE001
                pass
            e = errs(rec, b, ans)
            rows.append(dict(key=k, model=m, status=r.status, usage=u, cost=cost(u), crops=b["images"], vlm_name=rec["name_v"], oracle=rec["cat"], names_offered=b["names"],
                             answer=ans, p0=base, c1=e, w=rec["w"], kcal_gt=rec["kcal"], cands=b["cands"], user_text=b["text"]))
            tot[m] = tot.get(m, 0) + cost(u)
            print(k, m, r.status, u, f"${cost(u):.3f}", flush=True)
    a.out.write_text(json.dumps(dict(rows=rows, total_cost=tot, price_assumed=PRICE), indent=1))
    print("cost by model", {m: round(v, 3) for m, v in tot.items()})


def dry(a):
    recs = fm.records(a.split)
    chars = imgs = 0
    n = 0
    for r in recs:
        if not crops(a.crops, r["key"]):
            continue
        b = build(r, a.split, a.crops)
        chars += len(b["text"]) + len(SYSTEM) + len(json.dumps(SCHEMA)); imgs += len(b["images"]); n += 1
    tin = (chars / 3.8 + imgs * 280) / n                              # text chars/token ~3.8; detail=low image ~ 85-280 tokens (use 280)
    tout = 1800                                                  # reasoning + JSON answer, conservative
    per = (tin * PRICE["in"] + tout * PRICE["out"]) / 1e6
    print(f"{a.split}: {n} items, ~{tin:.0f} in-tokens/item, assumed {tout} out; ${per:.4f}/item sync, ${per / 2:.4f} batch; "
          f"full split batch ${n * per / 2:.2f}; 2 prompt variants x 2 efforts on TUNE + TEST once: see PREREG")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["dry", "pilot", "run", "score"])
    ap.add_argument("crops", type=Path)
    ap.add_argument("out", type=Path, nargs="?")
    ap.add_argument("--split", default="tune")
    ap.add_argument("--models", default="gpt-6.2-sol,gpt-6.1-terra")
    ap.add_argument("--effort", default="medium")
    ap.add_argument("--variant", type=int, default=2)
    ap.add_argument("--configs", default="")
    ap.add_argument("--sync", action="store_true")
    ap.add_argument("--dump")
    a = ap.parse_args()
    {"dry": dry, "pilot": pilot, "run": run_split, "score": score_cmd}[a.cmd](a)


if __name__ == "__main__":
    main()
