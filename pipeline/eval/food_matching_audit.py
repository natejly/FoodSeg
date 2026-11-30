"""Failure-class audit of name -> density row / FNDDS entry (results/food_matching/AUDIT.md). Rule-based and mechanical; counts are of
UNIQUE names in the universe (101 MF3D oracle names, 154 stored VLM names, 551 Nutrition5k ingredient names), under one level.

    cd pipeline && OMP_NUM_THREADS=4 python -m eval.food_matching_audit [L0|L1|L3]
"""
from __future__ import annotations

import csv
import sys

from eval import food_matching as fm
from foodscan import density_table as dt
from foodscan import matching as M
from foodscan import nutrition as N
from foodscan.naming import GENERIC

CUT = {"sliced", "chopped", "diced", "shredded", "grated", "cubed", "crumbled", "florets", "segments", "chunks", "slice", "flaked", "pitted"}
MODS = {"yellow", "red", "green", "purple", "white", "black", "orange", "blue", "brown", "pink", "golden", "fresh", "large", "small", "big"}
DISH = {"sandwich", "burrito", "salad", "soup", "curry", "pizza", "stew", "casserole", "taco", "lasagna", "quesadilla", "nachos", "sushi", "pie", "pasta"}


def universe() -> dict[str, set]:
    recs = fm.records()
    u = {"mf3d oracle": {r["name_o"] for r in recs}, "mf3d vlm": {r["name_v"] for r in recs} - {"food"}}
    u["n5k ingredients"] = {r["ingr"].strip() for r in csv.DictReader(open(fm.OUT / "n5k_ingredients_metadata.csv")) if r["ingr"].strip() not in ("", "deprecated")}
    return u


def classify(n: str, t: dt.DensityTable) -> dict[str, bool]:
    row, meth, _ = t.match(n)
    f = N.fndds_ranked(n, 1)
    nt = set(dt.norm(n).split()); rt = set(dt.norm(row.food).split()) if row else set()
    q = [w for w in N._toks(n, alias=True) if w not in N._SHAPE_WORDS]
    desc = (set(f[0]["head"]) | f[0]["rest"]) if f else set()
    return {
        "D1 proxy synonym (row shares no word with the name)": meth == "synonym" and not (nt & rt),
        "D2 fuzzy match to an unrelated row": meth == "fuzzy" and not (nt & rt),
        "D3 generic-mixture synonym (vegetable(s), ...)": dt.norm(n) in {dt.norm(x) for x in M.DROP_SYNONYMS},
        "D4 no row: kind / global median fallback": meth in ("kind", "global"),
        "D5 bare food name resolved to a cut-up row (whole item vs sliced / chopped)": bool(row) and bool(set(dt.norm(row.food).split()) & CUT) and not (nt & CUT),
        "D6 containing row exists but a proxy synonym won (L3 fixes)": False,
        "F1 FNDDS: no entry": not f,
        "F2 FNDDS: matched description misses a query word": bool(f) and bool(q) and not set(q) <= desc,
        "F3 FNDDS: alias token not in the table (donut, fries -> 'fries', chips)": any(w not in N._idf(str(N.DEFAULT_DATA_DIR / 'fndds' / 'fndds_2019_2020_per100g.csv')) for w in q) and bool(q),
        "F4 FNDDS: raw entry for a food normally eaten cooked, no state word": bool(f) and "raw" in desc and bool(set(q) & M.COOKED_DEFAULT) and not M.state_of(q),
        "F5 FNDDS: query state word ignored (steamed, grilled, fried)": bool(f) and bool(M.state_of(q)) and not (M.state_of(q) & M.state_of(desc)),
        "F6 modifier word (colour, size) not in the matched description": bool(f) and bool(set(q) & MODS - desc),
        "F7 part / shape word makes the wrong noun the head (tail, claw, leg, ring)": bool(q) and M.strip_parts(n) != n,
        "C1 composite dish name (with / and / dish noun)": bool(set(dt.norm(n).split()) & DISH) or " with " in n or " and " in n,
        "C2 composite name and no FNDDS entry explains all words": (bool(set(dt.norm(n).split()) & DISH) or " with " in n or " and " in n) and bool(f) and bool(q) and not set(q) <= desc,
        "G1 generic word (naming.GENERIC) used as a name": n.lower().strip() in GENERIC,
    }


def main(level="L0"):
    M.set_level(level)
    t = dt.DensityTable()
    u = universe()
    allc = {}
    for ds, names in u.items():
        for n in sorted(names):
            for k, v in classify(n, t).items():
                if v:
                    allc.setdefault(k, {}).setdefault(ds, []).append(n)
    print(f"# Matching audit at {level}\n\nUnique names: " + ", ".join(f"{k} {len(v)}" for k, v in u.items()) + "\n")
    print("| failure class | " + " | ".join(u) + " | examples |\n|---|" + "---|" * (len(u) + 1))
    for k in sorted(allc) if allc else []:
        ex = ", ".join((allc[k].get("mf3d oracle") or allc[k].get("mf3d vlm") or allc[k].get("n5k ingredients"))[:5])
        print(f"| {k} | " + " | ".join(str(len(allc[k].get(ds, []))) for ds in u) + f" | {ex} |")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "L0")
