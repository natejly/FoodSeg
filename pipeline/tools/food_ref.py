#!/usr/bin/env python3
"""food_ref: reference-table search CLI for an LLM agent with a shell (density-agent experiment, docs/DENSITY_AGENT.md).

Standard library only. Reads the tables from --data (default /home/nate/Thesis/data):
  fndds/fndds_2019_2020_per100g.csv     USDA FNDDS 2019-2020, 5,624 foods, kcal / protein / carb / fat per 100 g
  nutrition_local.csv                   a few extra foods (SR Legacy values) the pipeline falls back on
  density/bulk_density.csv              hand table, 175 rows (pipeline kinds, bulk + material density, provenance)
  density/bulk_density_fao.csv          15 curated FAO/INFOODS rows (pipeline level L1d)
  density/fndds_cup_density.csv         FNDDS household-measure (cup) densities, 4,133 foods
  density/ausnut_density.csv            AUSNUT 2023 density column, 3,609 foods
  density/fao/fao_infoods_density_v2_values.csv   FAO/INFOODS Density Database v2.0, 534 foods

    food_ref.py search-nutrition "cooked white rice" [-k 15]
    food_ref.py nutrition 11111111
    food_ref.py search-density "mashed potato" [-k 15]
    food_ref.py density-stats "mashed potato"
    food_ref.py kinds
    (add --json for machine-readable output; --data DIR to point at another copy of the tables)

Ranking is a small lexical scorer (idf-weighted query-word coverage, head-noun and whole-phrase bonuses, a penalty for words
the query did not ask for). It is NOT the pipeline's matcher (foodscan.matching, level L1b); the agent is meant to search, read,
compare sources and decide. No ground truth of any experiment item is stored in these tables except as ordinary table rows.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import re
import statistics
import sys
from functools import lru_cache
from pathlib import Path

DEFAULT_DATA = Path("/home/nate/Thesis/data")

# source id -> (human label, file under --data/density)
DENSITY_SOURCES = {
    "hand_table": "hand-curated bulk-density table (USDA SR cup weights, food-engineering tables, author estimates)",
    "hand_fao15": "15 curated FAO/INFOODS rows (beverages, dressings, jam, stew, casserole ...)",
    "fndds_cup": "USDA FNDDS household-measure (cup / fl oz) portion weights converted to g/mL",
    "ausnut": "AUSNUT 2023 (Food Standards Australia NZ) density column",
    "fao_infoods": "FAO/INFOODS Density Database v2.0 (Stumbo & Weiss 2011 values)",
}

# ---------------------------------------------------------------------------------------------- text normalisation


def _sing(w: str) -> str:
    """canonical stem: cookies / cookie / cooky -> cooky, brownies / brownie -> browny, berries / berry -> berry, fries / fry -> fry
    (both the -ies plural and the singular -ie map to -y, so every spelling of a word compares equal)."""
    if len(w) > 4 and w.endswith("ies"):
        return w[:-3] + "y"
    if len(w) > 4 and w.endswith("ie"):
        return w[:-2] + "y"
    if len(w) > 4 and w.endswith(("oes", "ches", "shes", "sses")):
        return w[:-2]
    if len(w) > 3 and w.endswith("s") and not w.endswith(("ss", "us")):
        return w[:-1]
    return w


def toks(s: str) -> list[str]:
    s = s.lower().replace("_", " ").replace("-", " ").replace("&", " and ")
    return [_sing(w) for w in re.sub(r"[^a-z0-9 ]", " ", s).split() if w]


def head_toks(s: str) -> list[str]:
    """tokens before the first comma (FNDDS / FAO descriptions put the food noun first: 'Rice, white, cooked')."""
    return toks(s.split(",")[0])


_DISH = {"sauce", "soup", "pie", "salad", "sandwich", "cake", "dressing", "bar", "gravy", "dip", "pudding", "casserole", "stew"}
_STOP = {"a", "an", "the", "of", "with", "and", "or", "in", "on", "to", "for", "nfs", "ns", "as", "from"}

# ---------------------------------------------------------------------------------------------- generic ranked index


class Index:
    """docs: list of dict(text=str, extra=...); optional `alt` list of alternative phrases (synonyms) per doc."""

    def __init__(self, docs: list[dict]):
        self.docs = docs
        df: dict[str, int] = {}
        for d in docs:
            d["_t"] = set(toks(d["text"]))
            d["_h"] = set(head_toks(d["text"]))
            d["_alt"] = [set(toks(a)) for a in d.get("alt", ())]
            d["_altl"] = [toks(a) for a in d.get("alt", ())]
            d["_tl"] = toks(d["text"])
            for t in d["_t"] | set().union(*d["_alt"]) if d["_alt"] else d["_t"]:
                df[t] = df.get(t, 0) + 1
        n = max(len(docs), 1)
        self.idf = {t: math.log((n + 1) / (c + 1)) + 0.3 for t, c in df.items()}

    def w(self, t: str) -> float:
        return self.idf.get(t, math.log(len(self.docs) + 2) + 0.3)

    def score(self, q: list[str], d: dict) -> float | None:
        qs = [t for t in q if t not in _STOP] or q
        if not qs:
            return None
        qset = set(qs)
        tot = sum(self.w(t) for t in qset)
        best = None
        # the doc's own words, and each synonym phrase, are scored; the best wins (a synonym equal to the query is near-exact)
        cand = [(d["_t"], d["_h"], d["_tl"], False)] + [(a, a, al, True) for a, al in zip(d["_alt"], d["_altl"])]
        for allw, hw, tl, is_alt in cand:
            hit = qset & allw
            if not hit:
                continue
            cover = sum(self.w(t) for t in hit) / tot
            s = 10 * cover
            if qset <= hw:
                s += 3                                       # every query word in the head phrase
            if set(tl) == qset or [t for t in tl if t not in _STOP] == [t for t in q if t not in _STOP]:
                s += 6                                       # the phrase IS the query
            if qs[-1] in allw:
                s += 1.5                                     # head noun (last query word) present
            extra = [t for t in allw if t not in qset and t not in _STOP]
            s -= 0.35 * sum(min(self.w(t), 3.0) for t in extra)
            if hw & _DISH - qset:
                s -= 3                                       # a different dish that merely contains the word ("Fry sauce" for "fries")
            if "nfs" in allw or "ns" in allw:
                s += 0.8                                     # the not-further-specified row is the generic average
            if is_alt:
                s -= 0.5
            if best is None or s > best:
                best = s
        return best

    def search(self, query: str, k: int) -> list[tuple[float, dict]]:
        q = toks(query)
        out = []
        for i, d in enumerate(self.docs):
            s = self.score(q, d)
            if s is not None and s > 0:
                out.append((s, i, d))
        out.sort(key=lambda x: (-x[0], x[1]))
        return [(s, d) for s, _, d in out[:k]]


# ---------------------------------------------------------------------------------------------- data loading


def _csv(path: Path):
    with open(path, newline="", encoding="utf-8") as f:
        yield from csv.DictReader(f)


def _f(x) -> float | None:
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


class Tables:
    def __init__(self, data: Path | str = DEFAULT_DATA):
        self.data = Path(data)
        self._fndds = None
        self._local = None
        self._dens = None

    def fndds_rows(self) -> list[dict]:
        if self._fndds is None:
            p = self.data / "fndds" / "fndds_2019_2020_per100g.csv"
            if not p.exists():
                raise SystemExit(f"missing {p}")
            self._fndds = [dict(code=r["food_code"], desc=r["description"], text=r["description"], kcal=_f(r["kcal"]), protein_g=_f(r["protein_g"]),
                                carb_g=_f(r["carb_g"]), fat_g=_f(r["fat_g"])) for r in _csv(p)]
        return self._fndds

    @property
    def fndds_index(self) -> Index:
        if not hasattr(self, "_fi"):
            self._fi = Index(self.fndds_rows())
        return self._fi

    def local_rows(self) -> list[dict]:
        if self._local is None:
            p = self.data / "nutrition_local.csv"
            self._local = [dict(text=r["name"], name=r["name"], kcal=_f(r["kcal"]), protein_g=_f(r["protein_g"]), carb_g=_f(r["carb_g"]),
                                fat_g=_f(r["fat_g"]), source=r["source"]) for r in _csv(p)] if p.exists() else []
        return self._local

    def density_rows(self) -> dict[str, list[dict]]:
        """source -> rows with keys text, alt, name, source, kind, g_ml, material_g_ml, basis, is_estimate, extra."""
        if self._dens is not None:
            return self._dens
        D = self.data / "density"
        out: dict[str, list[dict]] = {k: [] for k in DENSITY_SOURCES}

        def hand(path: Path, src: str):
            if not path.exists():
                return
            for r in _csv(path):
                out[src].append(dict(text=r["food"], alt=[x for x in r.get("synonyms", "").split(";") if x], name=r["food"], source=src, kind=r["kind"],
                                     g_ml=_f(r["bulk_density_g_ml"]), material_g_ml=_f(r.get("material_density_g_ml")), basis=r["basis"],
                                     provenance=r["source"], is_estimate=r.get("is_estimate") == "1", uncertainty=r.get("uncertainty", ""),
                                     synonyms=r.get("synonyms", "")))
        hand(D / "bulk_density.csv", "hand_table")
        hand(D / "bulk_density_fao.csv", "hand_fao15")
        p = D / "fndds_cup_density.csv"
        if p.exists():
            for r in _csv(p):
                out["fndds_cup"].append(dict(text=r["description"], name=r["description"], source="fndds_cup", kind="n/a (volume measure)", g_ml=_f(r["density_g_ml"]),
                                             material_g_ml=None, basis=f"{r['basis']} [{r['n_portions']} portion(s)]", provenance="USDA FNDDS 2019-2020 portion weights",
                                             is_estimate=False, food_code=r["food_code"]))
        p = D / "ausnut_density.csv"
        if p.exists():
            for r in _csv(p):
                out["ausnut"].append(dict(text=r["food_name"], name=r["food_name"], source="ausnut", kind="n/a", g_ml=_f(r["density_g_ml"]), material_g_ml=None,
                                          basis=f"AUSNUT 2023 key {r['public_food_key']}", provenance="AUSNUT 2023 density column", is_estimate=False))
        p = D / "fao" / "fao_infoods_density_v2_values.csv"
        if p.exists():
            for r in _csv(p):
                out["fao_infoods"].append(dict(text=r["food"], name=r["food"], source="fao_infoods", kind="n/a", g_ml=_f(r["density_g_ml"]), material_g_ml=None,
                                               basis=f"specific gravity {r.get('specific_gravity', '')}; biblio {r.get('biblio_id', '')}",
                                               provenance="FAO/INFOODS Density Database v2.0", is_estimate=False))
        self._dens = out
        self._dens_idx = {k: Index(v) for k, v in out.items() if v}
        return out

    def density_index(self, src: str) -> Index:
        self.density_rows()
        return self._dens_idx[src]


# ---------------------------------------------------------------------------------------------- commands


def search_nutrition(t: Tables, query: str, k: int = 15) -> dict:
    hits = [dict(code=d["code"], description=d["desc"], kcal=d["kcal"], protein_g=d["protein_g"], carb_g=d["carb_g"], fat_g=d["fat_g"], score=round(s, 2))
            for s, d in t.fndds_index.search(query, k)]
    loc = Index(t.local_rows()) if t.local_rows() else None
    local = [dict(name=d["name"], kcal=d["kcal"], protein_g=d["protein_g"], carb_g=d["carb_g"], fat_g=d["fat_g"], source=d["source"], score=round(s, 2))
             for s, d in (loc.search(query, 5) if loc else [])]
    return dict(query=query, fndds=hits, nutrition_local=local)


def nutrition_by_code(t: Tables, code: str) -> dict:
    code = str(int(code)) if str(code).strip().isdigit() else str(code).strip()
    row = next((d for d in t.fndds_rows() if d["code"] == code), None)
    if row is None:
        return dict(code=code, found=False)
    out = dict(code=code, found=True, description=row["desc"], kcal=row["kcal"], protein_g=row["protein_g"], carb_g=row["carb_g"], fat_g=row["fat_g"])
    cup = next((r for r in t.density_rows()["fndds_cup"] if r.get("food_code") == code), None)
    if cup:
        out["household_measure_density"] = dict(g_ml=cup["g_ml"], basis=cup["basis"])
    return out


def _dens_hit(s: float, d: dict) -> dict:
    h = dict(source=d["source"], name=d["name"], kind=d["kind"], g_ml=d["g_ml"], basis=d["basis"], is_estimate=d["is_estimate"], score=round(s, 2))
    if d.get("material_g_ml"):
        h["material_g_ml"] = d["material_g_ml"]
    if d.get("synonyms"):
        h["synonyms"] = d["synonyms"]
    if d.get("provenance") and d["source"].startswith("hand"):
        h["provenance"] = d["provenance"]
    if d.get("uncertainty"):
        h["uncertainty"] = d["uncertainty"]
    return h


def search_density(t: Tables, query: str, k: int = 15) -> dict:
    """top-k over every source pooled, ranked by score; each source also contributes at least its own best hit so none is hidden."""
    per: dict[str, list[tuple[float, dict]]] = {}
    for src in t.density_rows():
        if t.density_rows()[src]:
            per[src] = t.density_index(src).search(query, k)
    pool = sorted(((s, d) for v in per.values() for s, d in v), key=lambda x: -x[0])[:k]
    chosen = {id(d) for _, d in pool}
    for v in per.values():
        if v and id(v[0][1]) not in chosen:
            pool.append(v[0])
            chosen.add(id(v[0][1]))
    return dict(query=query, hits=[_dens_hit(s, d) for s, d in pool], sources_searched={s: len(t.density_rows()[s]) for s in per})


def density_stats(t: Tables, query: str, per_source: int = 5, margin: float = 2.5) -> dict:
    """per source: its best matches (score within `margin` of that source's best, at most `per_source`); min / median / max of g/mL per source and pooled."""
    srcs, pooled, medians = {}, [], []
    for src in t.density_rows():
        if not t.density_rows()[src]:
            continue
        res = t.density_index(src).search(query, per_source)
        if not res:
            srcs[src] = dict(n=0)
            continue
        top = res[0][0]
        keep = [(s, d) for s, d in res if s >= top - margin and d["g_ml"] is not None]
        vals = [d["g_ml"] for _, d in keep]
        pooled += vals
        medians.append(statistics.median(vals))
        srcs[src] = dict(n=len(vals), min=min(vals), median=statistics.median(vals), max=max(vals), best_name=keep[0][1]["name"], best_score=round(top, 2))
    out = dict(query=query, per_source=srcs, note="scores are lexical, not semantic: read the matched names before trusting a number")
    if pooled:
        out["pooled"] = dict(n=len(pooled), min=min(pooled), median=statistics.median(pooled), max=max(pooled))
        out["across_source_medians"] = dict(n=len(medians), min=min(medians), median=statistics.median(medians), max=max(medians))
    return out


KINDS_TEXT = """Kinds used by the hand density table (data/density/bulk_density.csv) and how the production pipeline (foodscan/density_table.py) turns a scan
volume into mass. The pipeline measures an ENVELOPE volume (visible top surface closed down to the container: air gaps between pieces are
inside it). Bulk density = mass / envelope volume, air included. Material density = mass / void-free solid volume.

kind    meaning                                                       pipeline mass rule                                 envelope/solid ratio
pile    loose heap of grains, cut-up or shredded food, rice, pasta,   envelope x bulk density                            1.18
        chopped vegetables, fries (air between pieces)
pieces  several distinct pieces laid out (nuggets, slices, cookies,   envelope x bulk density                            1.08
        wedges); table value is a cup-of-pieces density
puree   mashed / smooth / semi-liquid food that fills its container   envelope x bulk density                            1.00 (flat fill)
        (mashed potato, hummus, pudding, applesauce, yogurt)
liquid  pourable (soup, juice, milk, broth)                           envelope x bulk density                            1.00 (flat fill)
solid   one compact body measured as a bulk volume (steak, cheese     envelope x bulk density x a down-scale factor      1.08
        block, cooked / breaded / bone-in piece); some table rows are
        intact-muscle density, and the pipeline scales them down for
        breading, cooking loss and bone
leaf    loose leafy greens (spinach, lettuce)                         envelope x bulk density (cup weight of loose       15 (not used by the bulk rule)
                                                                      leaves; a plated heap is 1-2x denser than a cup)
single  (a pipeline label, not a table kind) ONE whole item: apple,   envelope / 1.28 x MATERIAL (whole-item) density      1.28
        egg, potato, kiwi; chosen by head noun (WHOLE_HEADS) and no
        cut-up word. Bakery (bagel, roll, muffin) is deliberately NOT
        'single' because its material density (void-free dough) is far too high for a porous baked item.
topping sauce / thin layer (head noun sauce, gravy, dressing ...);    envelope / 3.5 x material density; below 4 mm      3.5
        thin-layer rule when the item is under 4 mm high:
        footprint x 1.5 mm x material density

Pipeline kind decision: valid hint -> sauce-like head noun = topping -> countable whole item = single -> kind of the matched table row -> pile.
Pipeline density lookup order: exact name -> synonym -> contained-words -> fuzzy -> median of the kind (0.35 confidence) -> global median (0.2).

Cautions for estimating from a table row:
- USDA cup weights are for foods spooned into a measuring cup (not tamped). A heaped plate can be 10-25 % denser (packing) or looser (tossed salad).
- Compact whole pieces laid out neatly are usually denser than a table value for a cup of chunks of the same food (a cup packs loosely); a heaped or tossed
  pile is looser. Packing, not the food name, is the cue: use fill ratio = volume / (footprint x height) and the envelope/measured ratio from the scan geometry.
- 'pieces' and 'pile' rows for the same food can differ a lot (a cup of chopped meat versus an intact piece); choose by what the image shows.
- Rows flagged is_estimate=1 are author estimates, not measurements; so are all fao_infoods / fndds_cup / ausnut rows measurements of OTHER samples
  (cup portions, lab specific gravity), not of the item in front of you.
- The measured volume you are given is a scan volume of the item as it lies; define your density against THAT volume (mass = density x measured volume).
"""

# the numeric constants quoted above, checked against foodscan.density_table by tests/test_densagent_food_ref.py
KIND_CONSTANTS = {"pile": 1.18, "pieces": 1.08, "puree": 1.0, "liquid": 1.0, "solid": 1.08, "leaf": 15.0, "single": 1.28, "topping": 3.5}


# ---------------------------------------------------------------------------------------------- formatting


def _fmt_num(x, nd=2):
    return "n/a" if x is None else f"{x:.{nd}f}"


def fmt_nutrition(res: dict) -> str:
    L = [f"FNDDS 2019-2020 per 100 g, query: {res['query']!r}", "code      kcal  prot  carb   fat  description"]
    for h in res["fndds"]:
        L.append(f"{h['code']:<9} {h['kcal']:>5.0f} {h['protein_g']:>5.1f} {h['carb_g']:>5.1f} {h['fat_g']:>5.1f}  {h['description']}")
    if not res["fndds"]:
        L.append("(no FNDDS row shares a query word)")
    if res["nutrition_local"]:
        L.append("nutrition_local.csv hits (name, kcal, protein, carb, fat, source):")
        for h in res["nutrition_local"]:
            L.append(f"  {h['name']}: {h['kcal']:.0f} kcal, P {h['protein_g']:.1f}, C {h['carb_g']:.1f}, F {h['fat_g']:.1f}  [{h['source']}]")
    return "\n".join(L)


def fmt_code(res: dict) -> str:
    if not res["found"]:
        return f"FNDDS code {res['code']}: not found"
    s = (f"{res['code']}  {res['description']}\n  per 100 g: {res['kcal']:.0f} kcal, protein {res['protein_g']:.2f} g, carb {res['carb_g']:.2f} g, fat {res['fat_g']:.2f} g")
    if "household_measure_density" in res:
        h = res["household_measure_density"]
        s += f"\n  household-measure density: {h['g_ml']:.3f} g/mL ({h['basis']})"
    return s


def fmt_density(res: dict) -> str:
    L = [f"density hits for {res['query']!r} (g/mL; est=1 means an author estimate, not a measurement)",
         "source        kind               g/mL   est  name  |  basis"]
    for h in res["hits"]:
        extra = f" [material {h['material_g_ml']:.2f}]" if h.get("material_g_ml") else ""
        syn = f" | synonyms: {h['synonyms'][:80]}" if h.get("synonyms") else ""
        L.append(f"{h['source']:<13} {h['kind'][:18]:<18} {_fmt_num(h['g_ml'], 3):>6}  {int(h['is_estimate'])}    {h['name']}{extra}  |  {h['basis'][:160]}{syn}")
    L.append("searched: " + ", ".join(f"{s} ({n} rows)" for s, n in res["sources_searched"].items()))
    return "\n".join(L)


def fmt_stats(res: dict) -> str:
    L = [f"density stats for {res['query']!r} (g/mL)", "source        n   min    median  max    best match"]
    for s, v in res["per_source"].items():
        if not v["n"]:
            L.append(f"{s:<13} 0   -")
        else:
            L.append(f"{s:<13} {v['n']:<3} {v['min']:.3f}  {v['median']:.3f}   {v['max']:.3f}  {v['best_name'][:70]}")
    for key, lab in (("pooled", "all matches pooled"), ("across_source_medians", "median per source, then across sources")):
        if key in res:
            v = res[key]
            L.append(f"{lab}: n={v['n']} min {v['min']:.3f} median {v['median']:.3f} max {v['max']:.3f}")
    L.append(res["note"])
    return "\n".join(L)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0], formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data", default=str(DEFAULT_DATA), help="data directory holding fndds/, density/, nutrition_local.csv")
    ap.add_argument("--json", action="store_true", help="JSON output")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("search-nutrition", "search-density"):
        p = sub.add_parser(name)
        p.add_argument("query")
        p.add_argument("-k", type=int, default=15)
    p = sub.add_parser("nutrition")
    p.add_argument("food_code")
    p = sub.add_parser("density-stats")
    p.add_argument("query")
    sub.add_parser("kinds")
    a = ap.parse_args(argv)
    t = Tables(a.data)
    if a.cmd == "kinds":
        print(json.dumps(dict(text=KINDS_TEXT, envelope_to_solid_ratio=KIND_CONSTANTS), indent=1) if a.json else KINDS_TEXT)
        return 0
    if a.cmd == "search-nutrition":
        res, fmt = search_nutrition(t, a.query, a.k), fmt_nutrition
    elif a.cmd == "nutrition":
        res, fmt = nutrition_by_code(t, a.food_code), fmt_code
    elif a.cmd == "search-density":
        res, fmt = search_density(t, a.query, a.k), fmt_density
    else:
        res, fmt = density_stats(t, a.query), fmt_stats
    print(json.dumps(res, indent=1) if a.json else fmt(res))
    return 0


if __name__ == "__main__":
    sys.exit(main())
