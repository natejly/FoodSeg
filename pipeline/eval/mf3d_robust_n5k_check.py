"""Regression check of the new PROMPT_SPECIFIC / name_scan on plates (Nutrition5k overhead): old prompt vs new prompt,
same Qwen3-VL-8B (vLLM on $OPENAI_BASE_URL). Reports empty-answer rate, category-word rate, items per dish, and recall of
GT ingredients that hold >= 10 % of the dish mass (token overlap with any predicted name).

    python -m eval.mf3d_robust_n5k_check OUT.json [N=150]
"""
import json
import re
import sys
from concurrent.futures import ThreadPoolExecutor

from foodscan import naming
from eval.naming_bench import n5k_gt, n5k_image

OLD = (
    "You are labelling a photo of a meal for a nutrition study. List every distinct food item on the plate "
    "or in the bowl. Give each the MOST SPECIFIC common English name a diner would use: the exact fruit, "
    "vegetable, meat or dish ('kiwi', 'sweet potato', 'grilled chicken breast', 'white rice'), never a "
    "category word such as 'fruit', 'vegetable', 'meat', 'food', 'side', 'snack' or 'produce'. Name whole "
    "items as they are (a whole kiwi is 'kiwi', not 'kiwi slices'). Also give main ingredients and the "
    "container ('plate', 'bowl', 'cup', 'other'). Do not list utensils, the table, drinks, or the container "
    "itself. Do not merge distinct items. Do not explain. "
    "Answer with JSON only: {\"items\": [{\"name\": str, \"ingredients\": [str], \"container\": str}]}"
)
tok = lambda s: {w.rstrip("s") for w in re.findall(r"[a-z]+", s.lower()) if len(w) > 2}  # noqa: E731


def main():
    out, n = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 150
    ids, gt, _ = n5k_gt()
    ids = ids[:n]
    res = {}
    for tag, prompt in (("old", OLD), ("new", naming.PROMPT_SPECIFIC)):
        naming.PROMPTS["_cmp"] = prompt

        def one(i, prompt=prompt):
            fr = [n5k_image(i)]
            it = naming.name_foods(fr, "openai", None, prompt="_cmp", constrained=True)
            if tag == "new" and not it:                       # what name_scan adds on top
                it = naming.name_scan(fr)
            return i, [x["name"] for x in it]
        with ThreadPoolExecutor(16) as ex:
            names = dict(ex.map(one, ids))
        rec, tot = 0, 0
        for i in ids:
            mass = sum(g for _, g in gt[i]) or 1
            pt = set().union(*[tok(x) for x in names[i]]) if names[i] else set()
            for ing, g in gt[i]:
                if g >= 0.1 * mass:
                    tot += 1
                    rec += bool(tok(ing) & pt)
        res[tag] = {"n": len(ids), "empty": sum(not v for v in names.values()),
                    "generic_names": sum(x in naming.GENERIC for v in names.values() for x in v),
                    "items_per_dish": sum(len(v) for v in names.values()) / len(ids), "ingredient_recall_ge10pct": rec / max(tot, 1),
                    "n_ingredients": tot}
        print(tag, res[tag], flush=True)
    json.dump(res, open(out, "w"), indent=1)


if __name__ == "__main__":
    main()
