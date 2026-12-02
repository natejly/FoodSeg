"""Scene plan of the segmentation stress benchmark (s902000-s902059): which scans go on which dish.

Four strata of 15 scenes (scene id parity decides the dish: even plate, odd bowl):
  mixed       3-5 different foods, touching
  duplicates  2-4 copies of one small food + 1-2 other foods, touching
  lookalike   3-4 foods of similar mean colour (Lab of the texture, assets_sheet/texture_stats.json), touching
  sparse      control: no plan, the v2 layout (7 mm clearance, 2-4 foods); only listed under "control"
The plan feeds `python -m synth.batch --mesh-only --mesh-layout crowded --mesh-plan plan.json` (scene ids in "scenes").

  python -m synth.segbench_plan --index assets_mf3d.jsonl --texstats texture_stats.json --rejects asset_rejects.json --out plan.json
"""
from __future__ import annotations

import argparse
import itertools
import json
from pathlib import Path

import numpy as np

from . import mesh_place as mp

START = 902000
STRATA = (("mixed", 15), ("duplicates", 15), ("lookalike", 15), ("sparse", 15))
SEED = 902
ALLOW_DOWNRANKED = ("falafel_3", "nugget_2", "waffle_4")      # down-ranked only for a dull / duplicate-texture reason: fine for a stress benchmark
SMALL_CM2, SMALL_H = 30.0, 0.06                              # "small food" of the duplicates stratum (nugget, gyoza, strawberry, egg, ...)


def de(lab_a, lab_b) -> float:
    return float(np.linalg.norm(np.asarray(lab_a, float) - np.asarray(lab_b, float)))


def prep(index: str, texstats: str, rejects: str, use_downrank: bool = False) -> list[dict]:
    rj = json.load(open(rejects))
    bad = {r["id"] for r in rj.get("rejects", [])} | ({r["id"] for r in rj.get("downrank", []) if not any(t in r["id"] for t in ALLOW_DOWNRANKED)}
                                                     if not use_downrank else set())
    tex = json.load(open(texstats))
    out = []
    for line in open(index):
        a = json.loads(line)
        if a["id"] in bad or a.get("procedural") or a["id"] not in tex:
            continue
        a["lab"] = tex[a["id"]]["mean_lab"]
        sx, sy, h = mp.asset_dims(a)
        a["_area"] = mp.poly_area(mp.footprint_poly(a)) * 1e4          # cm2 (box fallback when the mesh is not readable)
        a["_h"] = h
        a["_circ"] = float(np.linalg.norm(mp.footprint_poly(a), axis=1).max())
        out.append(a)
    return out


def ok_for(a: dict, dish: str) -> bool:
    if dish == "plate":
        return mp.eligible(a, "plate", frozenset(), None, 0.11) is None
    return a["_h"] <= 0.05 and a["_circ"] <= 0.06 and float(a["volume_ml"]) <= 100.0


def small(a: dict) -> bool:
    return a["_area"] <= SMALL_CM2 and a["_h"] <= SMALL_H


def pick_weighted(rng, pool: list[dict], use: dict, k: int, area_left: float, same_cat_ok: bool = False) -> list[dict]:
    """k assets of distinct categories, favouring rarely used ones, total hull area <= area_left."""
    out, cats = [], set()
    for _ in range(40 * k):
        if len(out) == k:
            break
        cand = [a for a in pool if (same_cat_ok or a["category"] not in cats) and a["_area"] <= area_left - sum(o["_area"] for o in out)]
        if not cand:
            break
        w = np.array([1.0 / (1 + use.get(a["id"], 0)) ** 2 for a in cand])
        a = cand[int(rng.choice(len(cand), p=w / w.sum()))]
        out.append(a)
        cats.add(a["category"])
    return out


def lookalike_set(rng, pool: list[dict], use: dict, k: int, area_left: float, max_de: float, used_sets: set) -> tuple[list[dict], float]:
    """k distinct categories with the smallest max pairwise Lab distance (anchor drawn among the best, rarely used first)."""
    cands = []
    for anc in pool:
        near = sorted((a for a in pool if a["category"] != anc["category"]), key=lambda a: de(a["lab"], anc["lab"]))
        grp = [anc]
        for a in near:
            if len(grp) == k:
                break
            if a["category"] in {g["category"] for g in grp}:
                continue
            if max(de(a["lab"], g["lab"]) for g in grp) <= max_de:
                grp.append(a)
        if len(grp) == k and sum(g["_area"] for g in grp) <= area_left and frozenset(g["id"] for g in grp) not in used_sets:
            spread = max(de(x["lab"], y["lab"]) for x, y in itertools.combinations(grp, 2))
            cands.append((spread, grp))
    cands.sort(key=lambda c: c[0])
    if len({frozenset(g["id"] for g in c[1]) for c in cands}) < 3:
        raise ValueError("too few distinct sets")
    w = np.array([1.0 / (1 + sum(use.get(g["id"], 0) for g in c[1])) ** 2 for c in cands])
    spread, grp = cands[int(rng.choice(len(cands), p=w / w.sum()))]
    return grp, spread


def build(index: str, texstats: str, rejects: str, plate_cm2: float = 120.0, bowl_cm2: float = 80.0, seed: int = SEED) -> dict:
    rng = np.random.default_rng([seed, 1])
    assets = prep(index, texstats, rejects)
    use: dict[str, int] = {}
    scenes: dict[str, dict] = {}
    control: list[str] = []
    used_sets: set = set()
    sid_n = START
    for stratum, n in STRATA:
        for _ in range(n):
            sid = f"s{sid_n}"
            dish = "plate" if sid_n % 2 == 0 else "bowl"
            sid_n += 1
            if stratum == "sparse":
                control.append(sid)
                continue
            budget = plate_cm2 if dish == "plate" else bowl_cm2
            pool = [a for a in assets if ok_for(a, dish)]
            items: list[tuple[dict, int]] = []
            de_mean = None
            if stratum == "mixed":
                k = int(rng.integers(3, 6 if dish == "plate" else 5))
                for _ in range(400):                   # redraw until the k foods fit the dish (3 at least)
                    got = pick_weighted(rng, [a for a in pool if a["_area"] <= 0.45 * budget], use, k, budget)
                    if len(got) == k:
                        break
                items = [(a, 1) for a in got]
            elif stratum == "duplicates":
                sm = [a for a in pool if small(a) and a["_area"] * 2 <= 0.6 * budget]
                a0 = sm[int(rng.choice(len(sm), p=np.array([1 / (1 + use.get(a["id"], 0)) ** 2 for a in sm]) / sum(1 / (1 + use.get(a["id"], 0)) ** 2 for a in sm)))]
                ncp = int(rng.integers(2, 5))
                while ncp > 2 and a0["_area"] * ncp > 0.6 * budget:
                    ncp -= 1
                rest_pool = [a for a in pool if a["category"] != a0["category"] and (dish == "plate" or small(a) or a["_area"] < 20)]
                n_other = int(rng.integers(1, 3))
                others = pick_weighted(rng, rest_pool, use, n_other, budget - a0["_area"] * ncp)
                twins = [a for a in pool if a["category"] == a0["category"]]          # other scans of the same food (nugget_2)
                items = [(a0, ncp)] if len(twins) < 2 else [(a0, ncp - ncp // 2), (twins[int(rng.integers(len(twins)))], ncp // 2)]
                items += [(a, 1) for a in others]
            else:
                k = int(rng.integers(3, 5))
                grp = None
                for k_try, max_de in itertools.product(sorted({k, 3}, reverse=True), (14, 18, 22, 28, 36)):   # tightest colour spread that still gives k foods that fit the dish
                    try:
                        grp, de_mean = lookalike_set(rng, pool, use, k_try, budget, max_de, used_sets)
                        used_sets.add(frozenset(g["id"] for g in grp))
                        break
                    except ValueError:
                        continue
                if grp is None:                      # sets exhausted: allow a set used before (different dish geometry / placement)
                    used_sets.clear()
                    grp, de_mean = lookalike_set(rng, pool, use, 3, budget, 28, used_sets)
                    used_sets.add(frozenset(g["id"] for g in grp))
                if grp is None:
                    raise RuntimeError(f"{sid}: no lookalike set of {k} on a {dish}")
                items = [(a, 1) for a in grp]
            pieces = [{"id": a["id"], "name": a["name"], "category": a["category"]} for a, c in items for _ in range(c)]
            for a, _ in items:
                use[a["id"]] = use.get(a["id"], 0) + 1
            labs = [a["lab"] for a, _ in items]
            spread = max((de(x, y) for x, y in itertools.combinations(labs, 2)), default=0.0)
            scenes[sid] = {"stratum": stratum, "dish": dish, "items": pieces,
                           "hull_area_cm2": round(sum(a["_area"] * c for a, c in items), 1),
                           "lab": {a["id"]: a["lab"] for a, _ in items}, "colour_spread_dE": round(spread, 1)}
    return {"seed": seed, "start": START, "budget_cm2": {"plate": plate_cm2, "bowl": bowl_cm2}, "scenes": scenes, "control": control,
            "strata": {name: [f"s{START + sum(m for _, m in STRATA[:j]) + i}" for i in range(n)] for j, (name, n) in enumerate(STRATA)}}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--index", required=True)
    ap.add_argument("--texstats", required=True)
    ap.add_argument("--rejects", required=True)
    ap.add_argument("--plate-cm2", type=float, default=120.0)
    ap.add_argument("--bowl-cm2", type=float, default=80.0)
    ap.add_argument("--seed", type=int, default=SEED)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    plan = build(a.index, a.texstats, a.rejects, a.plate_cm2, a.bowl_cm2, a.seed)
    Path(a.out).write_text(json.dumps(plan, indent=1))
    for sid, s in plan["scenes"].items():
        print(sid, s["stratum"], s["dish"], f'{s["hull_area_cm2"]}cm2', f'dE{s["colour_spread_dE"]}', [i["name"] for i in s["items"]])


if __name__ == "__main__":
    main()
