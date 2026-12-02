"""Calorie-fallback measurements (results/kcal_fallback/README.md). Cluster only: needs the FNDDS csv in --data and an OpenAI-compatible LLM endpoint
(OPENAI_BASE_URL, NAMING_MODEL) for the `fill` / `accuracy` stages. Every LLM answer is cached (KCAL_FALLBACK_CACHE), so a rerun without the endpoint reproduces the numbers.

  fill      --names names.json --data DIR --out fill.json
            the names the table cannot price (synthetic sets + Nutrition5k vocabulary): the fallback chain for each, with provenance
  accuracy  --names names.json --data DIR --out acc.json [--n 300 --seed 0]
            names that match the table today: hide the whole-name row, run the chain, compare kcal/100 g with the hidden row (agreement with the table, not truth)
"""
from __future__ import annotations

import argparse
import json
import random
import statistics
import sys
import time
from pathlib import Path

import numpy as np


def _setup(data: Path, level: str = "L1b"):
    from foodscan import kcal_fallback as K, matching, nutrition as N
    matching.set_level(level)
    return K, N, (lambda n: N.local_per100g(n, data))


def _all_names(d: dict) -> dict[str, dict]:
    """name -> {"synthetic": item count, "n5k": occurrences}; the Nutrition5k placeholders 'deprecated' and '' are not foods."""
    out: dict[str, dict] = {}
    for n, c in d["synthetic"]["all"]["names"].items():
        out.setdefault(n, {})["synthetic"] = c
    for n in d["n5k"]["vocab"]:
        if n.strip() and n != "deprecated":
            out.setdefault(n, {})["n5k"] = d["n5k"]["occurrences"].get(n, 0)
    return out


def fill(names_json: Path, data: Path, out: Path, level: str) -> None:
    K, N, table = _setup(data, level)
    d = json.loads(names_json.read_text())
    names = _all_names(d)
    gen = N.generic_per100g(data)
    rows, t0 = [], time.time()
    for n in sorted(names):
        if table(n) is not None:
            continue
        per, prov, warn = K.price_per100(n, table_fn=table, generic_fn=lambda: gen)
        rows.append({"name": n, **names[n], "kind": prov["kind"], "kcal_per_100g": None if per is None else round(per["kcal"], 1), "warning": warn,
                     "provenance": prov})
        print(f"{n:22s} {prov['kind']:15s} {rows[-1]['kcal_per_100g']}  {[(i['name'], i['fraction']) for i in prov.get('ingredients', [])]}  {prov.get('fallback_reason') or ''}", flush=True)
    res = {"model": K.model_name(), "prompt_version": K.PROMPT_VERSION, "level": level, "seconds": round(time.time() - t0, 1), "n_unmatched_names": len(rows), "rows": rows}
    out.write_text(json.dumps(res, indent=1))


def _ci(x: np.ndarray, f, rng, n=2000):
    b = [f(x[rng.integers(0, len(x), len(x))]) for _ in range(n)]
    return [float(np.percentile(b, 2.5)), float(np.percentile(b, 97.5))]


def _stats(ape: list[float], seed: int) -> dict:
    if not ape:
        return {"n": 0}
    a, rng = np.asarray(ape), np.random.default_rng(seed)
    return {"n": len(a), "median_ape": float(np.median(a)), "median_ape_ci95": _ci(a, np.median, rng), "mean_ape": float(a.mean()), "mean_ape_ci95": _ci(a, np.mean, rng),
            "frac_within_20pct": float((a <= 0.2).mean()), "frac_within_20pct_ci95": _ci(a, lambda z: (z <= 0.2).mean(), rng)}


def accuracy(names_json: Path, data: Path, out: Path, level: str, n: int, seed: int, holdout_of: int | None = None) -> None:
    K, N, table = _setup(data, level)
    d = json.loads(names_json.read_text())
    names = _all_names(d)
    direct = {nm: table(nm) for nm in sorted(names)}
    pool = sorted(nm for nm, p in direct.items() if p is not None and not K.is_generic(nm))
    if holdout_of is None:
        pick = sorted(random.Random(seed).sample(pool, min(n, len(pool))))
    else:       # the names the seed-`holdout_of` run did not see (the prompt was revised after that run: this is the uncontaminated sample)
        seen = set(random.Random(holdout_of).sample(pool, min(n, len(pool))))
        rest = [x for x in pool if x not in seen]
        pick = sorted(random.Random(seed).sample(rest, min(n, len(rest))))
    gen = N.generic_per100g(data)
    n5k_truth = {nm: v["kcal_per_100g"] for nm, v in d["n5k"]["vocab"].items()}
    rows, t0 = [], time.time()
    for nm in pick:
        hid = (direct[nm]["matched"], direct[nm]["source"])

        def hidden(ing, hid=hid):
            p = table(ing)
            return None if p is not None and (p["matched"], p["source"]) == hid else p      # the whole-name row is the one thing an ingredient may not match
        per, prov, _ = K.price_per100(nm, table_fn=lambda _n: None, generic_fn=lambda: gen, per100_fn=hidden)
        raw = K.cache_get(K.model_name(), nm)
        try:        # does an ingredient of the first answer land on the hidden row itself? (then a rejection is an artifact of the test: such a name has a table row in deployment)
            self_hit = bool(raw) and any((p["matched"], p["source"]) == hid for p in (table(K._clean(x["name"])) for x in K.parse_answer(raw)) if p)
        except ValueError:
            self_hit = False
        r = {"self_hit": self_hit, "repair_used": "repair" in prov, "name": nm, "origin": [k for k in ("synthetic", "n5k") if k in names[nm]], "direct_kcal": direct[nm]["kcal"], "direct_row": direct[nm]["matched"],
             "kind": prov["kind"], "fb_kcal": per["kcal"], "generic_kcal": gen["kcal"], "n_ingredients": len(prov.get("ingredients", [])),
             "reject_reason": prov.get("fallback_reason"), "ingredients": [(i["name"], i["fraction"], i["matched"]) for i in prov.get("ingredients", [])],
             "d_prot": per["protein_g"] - direct[nm]["protein_g"], "d_carb": per["carb_g"] - direct[nm]["carb_g"], "d_fat": per["fat_g"] - direct[nm]["fat_g"]}
        if nm in n5k_truth:
            r["n5k_kcal"] = n5k_truth[nm]
        rows.append(r)
        print(f"{nm:28s} direct {r['direct_kcal']:6.1f}  {r['kind']:14s} {r['fb_kcal']:6.1f}  {r['ingredients'] or r['reject_reason']}", flush=True)
    ape = lambda rs, key: [abs(r[key] - r["direct_kcal"]) / r["direct_kcal"] for r in rs if r["direct_kcal"] > 0]   # noqa: E731
    acc = [r for r in rows if r["kind"] == "llm_ingredients"]
    art = [r for r in rows if r["kind"] != "llm_ingredients" and r["self_hit"]]
    notart = [r for r in rows if not (r["kind"] != "llm_ingredients" and r["self_hit"])]
    res = {"model": K.model_name(), "prompt_version": K.PROMPT_VERSION, "level": level, "seed": seed, "holdout_of": holdout_of, "n_names": len(rows), "n_pool": len(pool), "seconds": round(time.time() - t0, 1),
           "n_accepted": len(acc), "n_rejected_self_hit_artifact": len(art), "n_repair_used": sum(r["repair_used"] for r in rows), "n_accepted_after_repair": sum(r["repair_used"] for r in acc), "n_rejected_to_generic": len(rows) - len(acc), "rejection_rate": (len(rows) - len(acc)) / max(len(rows), 1),
           "rejection_reasons": {k: sum(1 for r in rows if r["kind"] != "llm_ingredients" and (r["reject_reason"] or "").split(":")[0].split("(")[0][:40] == k)
                                 for k in sorted({(r["reject_reason"] or "").split(":")[0].split("(")[0][:40] for r in rows if r["kind"] != "llm_ingredients"})},
           "arms": {"llm_accepted_only": _stats(ape(acc, "fb_kcal"), seed), "chain_all_names (rejected -> generic)": _stats(ape(rows, "fb_kcal"), seed),
                    "chain_excluding_self_hit_rejections": _stats(ape(notart, "fb_kcal"), seed), "generic_on_same_names_excluding_self_hit": _stats(ape(notart, "generic_kcal"), seed + 1),
                    "baseline_generic_median": _stats(ape(rows, "generic_kcal"), seed + 1)},
           "split_accepted": {"single_ingredient": _stats(ape([r for r in acc if r["n_ingredients"] == 1], "fb_kcal"), seed),
                              "composite_2plus": _stats(ape([r for r in acc if r["n_ingredients"] > 1], "fb_kcal"), seed)},
           "split_by_origin_chain": {o: _stats(ape([r for r in rows if o in r["origin"]], "fb_kcal"), seed) for o in ("synthetic", "n5k")},
           "baseline_generic_on_accepted": _stats(ape(acc, "generic_kcal"), seed + 1),
           "macro_signed_diff_median_g_per_100g_accepted": {k: float(np.median([r[k] for r in acc])) if acc else None for k in ("d_prot", "d_carb", "d_fat")}}
    n5k = [r for r in rows if "n5k_kcal" in r and r["n5k_kcal"] > 0]
    if n5k:    # secondary: Nutrition5k's own measured kcal/100 g of the ingredient (a second reference, not truth either: it is a lab / USDA value for a different state of the food)
        ap = lambda key: [abs(r[key] - r["n5k_kcal"]) / r["n5k_kcal"] for r in n5k]   # noqa: E731
        res["vs_n5k_ingredient_kcal"] = {"n": len(n5k), "table_direct": _stats(ap("direct_kcal"), seed), "chain": _stats(ap("fb_kcal"), seed), "generic": _stats(ap("generic_kcal"), seed + 1)}
    res["rows"] = rows
    out.write_text(json.dumps(res, indent=1))
    print(json.dumps({k: v for k, v in res.items() if k != "rows"}, indent=1))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=("fill", "accuracy"))
    ap.add_argument("--names", type=Path, required=True)
    ap.add_argument("--data", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--level", default="L1b")
    ap.add_argument("--n", type=int, default=300)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--holdout-of", type=int, default=None)
    a = ap.parse_args()
    fill(a.names, a.data, a.out, a.level) if a.cmd == "fill" else accuracy(a.names, a.data, a.out, a.level, a.n, a.seed, a.holdout_of)
