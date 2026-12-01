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


def candidates(names: list[str]) -> dict:
    M.set_level("L1")
    fn, dn = {}, {}
    for n in names:
        if e1.eff(n) == "food":
            continue
        for r in N.fndds_ranked(n, K_FN):
            fn.setdefault(r["code"], dict(code=r["code"], desc=r["desc"], kcal100=r["nutr"]["kcal"], via=n))
        for r, _ in dt.default_table().rank(n, K_DN):
            dn.setdefault(r.food, dict(food=r.food, kind=r.kind, bulk=r.bulk, material=r.material, via=n))
    fn, dn = list(fn.values())[:MAX_FN], list(dn.values())[:MAX_DN]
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
def price(rec: dict, b: dict, a: dict | None, vol: float) -> dict:
    """C1 mass (g) and kcal at volume `vol`; a=None or unusable answer -> P0 (pipeline) values. Returns mass, kcal, used ('C1'|'P0'), kind, kcal100."""
    n0 = e1.eff(rec["name_v"])
    from eval.mass_budget import mass_for
    p0m = mass_for(n0, vol, rec["fp"], rec["hh"])["mass_g"]
    per0 = N.generic_per100g() if n0 == "food" else (N.local_per100g(n0) or N.generic_per100g())
    out = dict(mass=p0m, kcal=p0m * per0["kcal"] / 100, used="P0", kind=dt.infer_kind(n0, None)[0], kcal100=per0["kcal"])
    if not a:
        return out
    fn = {x["id"]: x for x in b["cands"]["fn"]}
    dn = {x["id"]: x for x in b["cands"]["dn"]}
    kind = KIND_MAP.get(a["kind"], a["kind"])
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
    vm = carved_mass_volume(vol, kind)
    m = dt.estimate_mass(row["food"], kind, vm, rec["fp"], rec["hh"])["mass_g"]
    adj = a.get("adjusted_density_g_ml")
    if adj and row["bulk"] > 0:
        m *= min(max(adj / row["bulk"], 0.5), 2.0)             # the model's adjustment as a ratio to the chosen row, clipped to x0.5..x2
    return dict(mass=m, kcal=m * k100 / 100, used="C1", kind=kind, kcal100=k100)


def errs(rec: dict, b: dict, a: dict | None) -> dict:
    p = price(rec, b, a, rec["carved"])
    pv = price(rec, b, a, rec["V"])
    return dict(used=p["used"], kind=p["kind"], mass_g=p["mass"], kcal=p["kcal"], mass_ape=100 * abs(p["mass"] / rec["w"] - 1), kcal_ape=100 * abs(p["kcal"] / rec["kcal"] - 1),
                dens_ape_V=100 * abs(pv["mass"] / rec["w"] - 1), kcal100=p["kcal100"])


def cost(u, scale: float = 1.0) -> float:
    return scale * (u["in"] * PRICE["in"] + u["out"] * PRICE["out"]) / 1e6


def client():
    from dotenv import load_dotenv
    from openai import OpenAI
    load_dotenv(ROOT / ".env")
    return OpenAI()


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
    ap.add_argument("cmd", choices=["dry", "pilot"])
    ap.add_argument("crops", type=Path)
    ap.add_argument("out", type=Path, nargs="?")
    ap.add_argument("--split", default="tune")
    ap.add_argument("--models", default="gpt-6.2-sol,gpt-6.1-terra")
    ap.add_argument("--effort", default="medium")
    a = ap.parse_args()
    {"dry": dry, "pilot": pilot}[a.cmd](a)


if __name__ == "__main__":
    main()
