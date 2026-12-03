import json
from collections import Counter

import numpy as np

from eval import poolwide_ng2_plan as N
from eval.poolwide_split import unit_of


def asset(i, cat, area=12.0, vol=40.0, lab=(60, 10, 20)):
    return {"id": f"m{i}", "category": cat, "name": cat.lower(), "volume_ml": vol, "extent_m": [0.05, 0.04, 0.03], "_area": area, "_h": 0.03, "_circ": 0.03,
            "lab": list(lab), "fmt": "obj"}


def pool():
    out, i = [], 0
    for cat, n in (("Chicken_Nugget", 8), ("Chicken_wings", 6), ("Shrimp", 1), ("Tortilla_Chips", 2), ("Avocado", 3), ("Bell Pepper", 2), ("Gyoza", 2), ("Sandwich", 3), ("Peach", 2),
                   ("Quickbread", 2), ("Cereal bars", 2), ("Quesadilla", 2)):
        for _ in range(n):
            out.append(asset(i, cat, lab=(40 + 4 * (i % 9), 5 * (i % 5), 3 * (i % 7))))
            i += 1
    return out


def test_family_cap_and_balance():
    p = pool()
    scenes, order, st = N.build_set(p, 120, 1, 990000, "test", "confirm", "v1", 0.10, 991)
    assert len(order) == 120 and all(s in scenes for s in order)
    items = Counter(unit_of(i["category"]) for s in scenes.values() for i in s["items"])
    tot = sum(items.values())
    chick = max(v for k, v in items.items() if k.startswith("Chicken"))
    # the 14 chicken meshes are ONE family: its share stays near the cap although it holds 14 of 32 meshes
    assert chick / tot < 0.16, (chick / tot, items)
    assert len(items) >= 10
    assert st["max_family_share"] == max(items.values()) / tot


def test_plan_items_carry_family_and_ids_are_in_the_s99_block():
    scenes, order, _ = N.build_set(pool(), 10, 2, 991000, "test", "confirm", "v2", 0.10, 992)
    assert all(sid.startswith("s991") for sid in scenes)
    s = scenes[order[0]]
    assert s["recipe"] == "v2" and s["set"] == "confirm" and s["split"] == "test" and s["seed"] == 992
    assert all("family" in i for i in s["items"])


def test_queue_order_and_fields():
    pl = pool()
    sc, orders, scenes = {}, {}, {}
    for name, (lab, bases, seeds) in N.SETS.items():
        for rec in ("v1", "v2"):
            s, o, _ = N.build_set(pl, 6, seeds[rec], bases[rec], lab, name, rec, 0.5, seeds[rec])
            scenes.update(s)
            orders[f"{name}_{rec}"] = o
    q = [json.loads(l) for l in N.queue_lines(orders, scenes, {})]
    assert [x["set"] for x in q[:12]] == ["confirm"] * 12                      # CONFIRM first
    assert [x["recipe"] for x in q[:4]] == ["v1", "v2", "v1", "v2"]
    assert all(set(x) >= {"sid", "split", "set", "layout", "seed", "recipe"} for x in q)
    assert len({x["sid"] for x in q}) == len(q) == 36


def test_split_v2b_moves_only_fresh_placeable():
    rows = [{"id": "a", "category": "Apple", "name": "apple", "extent_m": [.07] * 3, "volume_ml": 200}, {"id": "b", "category": "Edamame", "name": "edamame", "extent_m": [.07] * 3, "volume_ml": 5},
            {"id": "c", "category": "Lasagna", "name": "lasagna", "extent_m": [.1] * 3, "volume_ml": 300}, {"id": "d", "category": "Gyoza", "name": "gyoza", "extent_m": [.05] * 3, "volume_ml": 20}]
    s2 = {"categories": {"train": ["Apple", "Edamame", "Lasagna"], "val": [], "test": ["Gyoza"]}, "families": [], "meshes": [dict(id=r["id"], category=r["category"], split="train", status="usable") for r in rows]}
    s1 = {"meshes": [{"id": "a", "category": "Apple", "status": "usable"}, {"id": "d", "category": "Gyoza", "status": "usable"}]}
    pl = {"Apple": {"plate": 1, "bowl": 0}, "Edamame": {"plate": 1, "bowl": 1}, "Lasagna": {"plate": 0, "bowl": 0}, "Gyoza": {"plate": 1, "bowl": 1}}
    out = N.make_split_v2b(rows, s2, s1, pl)
    assert [m["family"] for m in out["moved"]] == ["Edamame"]               # Apple is not fresh, Lasagna cannot be placed
    assert "Edamame" in out["categories"]["test"] and "Lasagna" in out["categories"]["train"]
    assert out["n_fresh_heldout_placeable"] == 1
