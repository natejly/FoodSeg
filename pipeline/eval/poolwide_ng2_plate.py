"""nightgen2, plates only: re-plan of everything NOT YET STARTED (owner's rule 2026-12-03: bowls are out of scope; CLAUDE.md "Scope: plates only").

    python -m eval.poolwide_ng2_plate plan --pool pool_v2_index.jsonl --split SPLIT_v2b.json --split-v1 SPLIT_v1.json --cache prep_cache.json \
        --old-plan plan.json --old-queue queue.jsonl --manifest manifest.jsonl --claimed claimed_sids.txt --out-dir DIR [--targets confirm=200,val=100,train=300]

What is kept from eval.poolwide_ng2_plan: the split (SPLIT_v2b = SPLIT_v2 as revised: category- and family-disjoint, CONFIRM = held-out v2 meshes only), the families and their fresh flags
(`plan/families.json`), the scene composition (`eval.nightgen_plan.scene_items`, unchanged: strata mixed / duplicates / lookalike / sparse, crowded gap 0.1-0.4 mm, same budgets and
placement filters `synth.segbench_plan.ok_for`), the usage-based draw weight (FAMILIES equally likely) and the family cap (10 % CONFIRM, 12 % others when feasible), both recipes (v1 / v2)
drawn about half each, the queue order (CONFIRM first, then 3 train : 1 val).  What changes: every scene is a PLATE scene (the four strata cycle on plates only), only plate-eligible meshes
are in the draw pool (so "families equally likely" and the cap are measured on what plates can serve), the family / mesh usage of the plate scenes that already started (accepted or in
flight) is the starting state of the draw (so the finished set is balanced, not only the new part), both recipes are drawn jointly (the cap holds for the set as a whole), and the new
scene ids are the old ones + 200 (s990200..., so none collides with an existing or planned id).  Targets count accepted PLATE scenes only (existing accepted plate scenes count).

Outputs in DIR: plan.json (every old scene unchanged + the new plate scenes), queue_new.jsonl (the new queue lines only; the swap script keeps the lines of started scenes),
plateonly_stats.json (seeds, per-set family tables of the projected finished set, ids), id_map.json, plateability.json (which fresh foods plates can serve under the existing rules).
Nothing here looks at images or method outputs: only plan / manifest metadata (dish, family, counts).
"""
from __future__ import annotations

import argparse
import json
import math
from collections import Counter
from pathlib import Path

import numpy as np

from synth import segbench_plan as sp

from . import nightgen_plan as npl
from . import poolwide_ng2_plan as N
from .poolwide_split import unit_of

STRATA = ("mixed", "duplicates", "lookalike", "sparse")
ID_OFFSET = 200
PLAN_SEED = {"confirm": {"v1": 4991, "v2": 4992}, "val": {"v1": 4993, "v2": 4994}, "train": {"v1": 4995, "v2": 4996}}   # planner rng (the render seeds stay N.SETS)
RECIPES = ("v1", "v2")
OLD_N = {"confirm": 115, "val": 58, "train": 170}                                                                          # old plan: scenes per recipe


# ---------------------------------------------------------------- what already started
def read_jsonl(p) -> list[dict]:
    return [json.loads(l) for l in open(p) if l.strip()] if Path(p).exists() else []


def started_scenes(old_plan: dict, old_queue: list[dict], rows: list[dict], claimed: set[str]) -> list[dict]:
    """every claimed scene -> {sid, set, recipe, dish, state}.  state: accepted | pending (in flight, or a rejected first attempt whose retry is coming) | failed (final).
    Only plate scenes with state accepted / pending seed the new draw."""
    qd = {q["sid"]: q for q in old_queue}
    by: dict[str, list[dict]] = {}
    for r in rows:
        by.setdefault(r["scene"], []).append(r)
    out = []
    for sid in sorted(claimed):
        sc = old_plan["scenes"][sid]
        rs = sorted(by.get(sid, []), key=lambda r: r["attempt"])
        if any(r["status"] == "accepted" for r in rs):
            state = "accepted"
        elif rs and (rs[-1]["status"] in ("gen_failed", "finalize_failed") or (rs[-1]["status"] == "rejected" and rs[-1]["attempt"] >= 1)):
            state = "failed"
        else:
            state = "pending"
        out.append({"sid": sid, "set": sc["set"], "recipe": qd[sid]["recipe"], "dish": sc["dish"], "state": state})
    return out


def seed_state(started: list[dict], old_plan: dict) -> dict:
    """per set: usage counters of the started PLATE scenes that are (or will be) accepted"""
    st: dict = {}
    for s in started:
        if s["dish"] != "plate" or s["state"] == "failed":
            continue
        d = st.setdefault(s["set"], {"fam_items": Counter(), "mesh_items": Counter(), "used_sets": set(), "strata": {r: Counter() for r in RECIPES}, "n": Counter()})
        sc = old_plan["scenes"][s["sid"]]
        for it in sc["items"]:
            d["fam_items"][unit_of(it["category"])] += 1
            d["mesh_items"][it["id"]] += 1
        if sc["stratum"] == "lookalike":
            d["used_sets"].add(frozenset(i["id"] for i in sc["items"]))
        d["strata"][s["recipe"]][sc["planned_stratum"]] += 1
        d["n"][s["recipe"]] += 1
    return st


def empty_seed() -> dict:
    return {"fam_items": Counter(), "mesh_items": Counter(), "used_sets": set(), "strata": {r: Counter() for r in RECIPES}, "n": Counter()}


# ---------------------------------------------------------------- the plate-only balanced draw
def build_plate_set(pool: list[dict], set_name: str, split_label: str, n_per_recipe: int, bases: dict, seeds: dict, cap: float, run_seeds: dict, rng_seed: dict,
                    init: dict | None = None, min_items_for_cap: int = 40) -> tuple[dict, dict, dict]:
    """both recipes drawn jointly (alternating) with ONE family / mesh usage state, started from `init`.  -> scenes, {recipe: [sid]}, stats (of the new part only)"""
    pool = [a for a in pool if sp.ok_for(a, "plate")]
    init = init or empty_seed()
    rngs = {r: np.random.default_rng([rng_seed[r], 1]) for r in RECIPES}
    fam_of = {a["id"]: unit_of(a["category"]) for a in pool}
    n_in_fam = Counter(fam_of.values())
    fam_items = Counter(init["fam_items"])
    mesh_items = Counter(init["mesh_items"])
    used_sets = set(init["used_sets"])
    strata = {r: Counter(init["strata"][r]) for r in RECIPES}
    scenes: dict = {}
    order: dict = {r: [] for r in RECIPES}
    capped: Counter = Counter()
    fam_new: Counter = Counter()
    for i in range(n_per_recipe):
        for rec in RECIPES:
            planned = min(STRATA, key=lambda s: (strata[rec][s], STRATA.index(s)))
            layout = "sparse" if planned == "sparse" else "crowded"
            sid = f"s{bases[rec] + i}"
            total = sum(fam_items.values())
            feasible_cap = len(n_in_fam) >= math.ceil(1 / cap) + 2
            full = {f for f, c in fam_items.items() if feasible_cap and total >= min_items_for_cap and c / total > cap}
            for f in full:
                capped[f] += 1
            sub = [a for a in pool if fam_of[a["id"]] not in full] or pool
            res = None
            for pl_ in (sub, pool):                                     # the cap yields to feasibility
                try:
                    res = npl.scene_items(rngs[rec], pl_, N.eff_use(pl_, fam_items, mesh_items, fam_of, n_in_fam), used_sets, planned, "plate", layout)
                    break
                except RuntimeError:
                    continue
            if res is None:
                raise RuntimeError(f"no plate scene for {planned} in set {set_name}")
            got, items, spread = res
            if got == "sparse":
                layout = "sparse"
            pieces = [{"id": a["id"], "name": a["name"], "category": a["category"], "family": fam_of[a["id"]]} for a, c in items for _ in range(c)]
            for a, c in items:
                fam_items[fam_of[a["id"]]] += c
                fam_new[fam_of[a["id"]]] += c
                mesh_items[a["id"]] += c
            strata[rec][planned] += 1
            scenes[sid] = {"split": split_label, "set": set_name, "recipe": rec, "stratum": got, "planned_stratum": planned, "dish": "plate", "layout": layout,
                           "items": pieces, "hull_area_cm2": round(sum(a["_area"] * c for a, c in items), 1), "colour_spread_dE": round(spread, 1), "seed": run_seeds[rec],
                           "plate_only_replan": True}
            order[rec].append(sid)
    tot = sum(fam_items.values())
    stats = {"items_total_with_seed": tot, "items_new": sum(fam_new.values()), "families_used": len(fam_items), "max_family_share": (max(fam_items.values()) / tot) if tot else 0.0,
             "scenes_with_capped_family": dict(capped), "plate_meshes_in_pool": len(pool), "families_in_pool": len(n_in_fam)}
    return scenes, order, stats


def merge_queue(orders: dict, scenes: dict, started_per_recipe: Counter | None = None) -> list[str]:
    """ids in queue order for ONE set: the recipe with fewer scenes (started + queued) goes next, so the set stays about half v1 / half v2"""
    cnt = Counter(started_per_recipe or {})
    ptr = {r: 0 for r in RECIPES}
    out = []
    while any(ptr[r] < len(orders[r]) for r in RECIPES):
        cand = [r for r in RECIPES if ptr[r] < len(orders[r])]
        r = min(cand, key=lambda r: (cnt[r], RECIPES.index(r)))
        out.append(orders[r][ptr[r]])
        ptr[r] += 1
        cnt[r] += 1
    return out


def queue_lines_plate(order_by_set: dict[str, list[str]], scenes: dict, n0: int = 1000) -> list[str]:
    """CONFIRM first, then blocks of 3 train : 1 val (as in the original queue); same line format as eval.poolwide_ng2_plan.queue_lines"""
    q, vi, ti = list(order_by_set.get("confirm", [])), 0, 0
    val, train = order_by_set.get("val", []), order_by_set.get("train", [])
    while vi < len(val) or ti < len(train):
        for _ in range(3):
            if ti < len(train):
                q.append(train[ti])
                ti += 1
        if vi < len(val):
            q.append(val[vi])
            vi += 1
    out = []
    for k, sid in enumerate(q):
        s = scenes[sid]
        out.append(json.dumps({"n": n0 + k, "sid": sid, "split": s["split"], "set": s["set"], "stratum": s["stratum"], "dish": s["dish"], "layout": s["layout"],
                               "seed": s["seed"], "n_items": len(s["items"]), "recipe": s["recipe"]}))
    return out


# ---------------------------------------------------------------- tables
def projected_table(seed: dict, scenes: dict, order: list[str], need: int, fam_info: dict) -> dict:
    """family table of the finished set if every plate scene is accepted: the started plate items + the first `need` new scenes of the queue order"""
    fam = Counter(seed["fam_items"])
    n_scenes = sum(seed["n"].values())
    take = order[:max(need, 0)]
    for sid in take:
        for it in scenes[sid]["items"]:
            fam[it["family"]] += 1
    n_scenes += len(take)
    tot = sum(fam.values())
    tab = [{"family": f, "fresh": bool(fam_info.get(f, {}).get("fresh")), "meshes": fam_info.get(f, {}).get("n_meshes"), "items": c, "share": c / tot if tot else 0.0}
           for f, c in fam.most_common()]
    fresh = [t for t in tab if t["fresh"]]
    return {"scenes": n_scenes, "items": tot, "families": len(tab), "fresh_families": len(fresh), "fresh_items": sum(t["items"] for t in fresh),
            "fresh_item_share": sum(t["items"] for t in fresh) / tot if tot else 0.0, "max_family_share": max((t["share"] for t in tab), default=0.0), "table": tab}


def plateability(usable: list[dict], fam_info: dict, cat_split: dict) -> dict:
    """for every held-out fresh family: how many meshes the EXISTING plate rule (sp.ok_for -> mesh_place.eligible, plate radius 0.11 m) admits, and which scene strata can DRAW each
    of them under the unchanged filters of nightgen_plan.scene_items (crowded plate budget 140 cm2, sparse plate budget 80 cm2).  Plus the families that no dish can serve, with the reason."""
    from synth import mesh_place as mp
    bud_c, bud_s = npl.BUDGET["crowded"]["plate"], npl.BUDGET["sparse"]["plate"]
    by_cat: dict = {}
    for a in usable:
        by_cat.setdefault(a["category"], []).append(a)
    out: dict = {"rule": "sp.ok_for(a, 'plate') = mesh_place.eligible(a, 'plate', max_plate_r 0.11): volume <= MAX_VOL_ML['plate'], footprint radius <= 0.9 * 0.11 m", "families": {}, "unplaceable": {}}
    for u, f in sorted(fam_info.items()):
        ms = [a for c in f["categories"] for a in by_cat.get(c, [])]
        ok = [a for a in ms if sp.ok_for(a, "plate")]
        ok_bowl = [a for a in ms if sp.ok_for(a, "bowl")]
        if f["fresh"] and f["split"] == "test" or (f["fresh"] and not ok):
            rec = {"split": f["split"], "fresh": f["fresh"], "meshes": len(ms), "plate_eligible": len(ok), "bowl_eligible": len(ok_bowl)}
            if ok:
                ar = sorted(a["_area"] for a in ok)
                rec.update({"area_cm2_min": round(ar[0], 1), "area_cm2_median": round(ar[len(ar) // 2], 1), "area_cm2_max": round(ar[-1], 1),
                            "drawable_mixed_k<5": sum(a["_area"] <= 0.45 * bud_c for a in ok), "drawable_sparse_k<5": sum(a["_area"] <= 0.5 * bud_s for a in ok),
                            "drawable_duplicates_companion": sum(a["_area"] <= bud_c for a in ok)})
                out["families"][u] = rec
            else:
                why = Counter()
                for a in ms:
                    why[mp.eligible(a, "plate", frozenset(), None, 0.11) or "ok"] += 1
                rec["plate_reasons"] = dict(why)
                rec["volume_ml_range"] = [round(min(a["volume_ml"] for a in ms), 1), round(max(a["volume_ml"] for a in ms), 1)] if ms else None
                rec["footprint_radius_cm_min"] = round(min(a["_circ"] for a in ms) * 100, 1) if ms else None
                out["unplaceable"][u] = rec
    return out


# ---------------------------------------------------------------- command
def cmd_plan(a) -> None:
    rows = [json.loads(l) for l in open(a.pool) if l.strip()]
    s1 = json.loads(Path(a.split_v1).read_text())
    sv = json.loads(Path(a.split).read_text())
    cat_split = {c: s for s, cs in sv["categories"].items() for c in cs}
    usable = N.prepped(a.pool, None, None, a.cache)
    old_plan = json.loads(Path(a.old_plan).read_text())
    old_queue = read_jsonl(a.old_queue)
    mrows = read_jsonl(a.manifest)
    claimed = {l.strip() for l in open(a.claimed) if l.strip()}
    started = started_scenes(old_plan, old_queue, mrows, claimed)
    seeds = seed_state(started, old_plan)
    fam_all = N.family_table(rows, cat_split, s1)
    fam_info = {u: {"split": f["split"], "fresh": f["fresh"], "categories": f["categories"], "n_meshes": f["n_meshes"]} for u, f in fam_all.items()}
    pools = {"confirm": [x for x in usable if cat_split[x["category"]] == "test"], "val": [x for x in usable if cat_split[x["category"]] == "val"],
             "train": [x for x in usable if cat_split[x["category"]] == "train"]}
    n_scenes = {"confirm": a.n_confirm, "val": a.n_val, "train": a.n_train}
    caps = {"confirm": a.cap, "val": a.cap_other, "train": a.cap_other}
    targets = {k: int(v) for k, v in (x.split("=") for x in a.targets.split(","))}
    old_ids = set(old_plan["scenes"])
    out = Path(a.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    all_new, order_by_set, stats, tables, id_map = {}, {}, {}, {}, {}
    plan_sets = [x for x in a.sets.split(",") if x]
    for name, (split_label, bases0, run_seeds) in N.SETS.items():
        if name not in plan_sets:
            continue                                                  # this set is left exactly as it is in the live queue / plan
        bases = {r: b + a.id_offset for r, b in bases0.items()}
        init = seeds.get(name) or empty_seed()
        best = None
        for k in range(a.seed_tries if name == "confirm" else a.seed_tries_other):
            rs = {r: PLAN_SEED[name][r] * 100 + k for r in RECIPES}
            sc, od, st = build_plate_set(pools[name], name, split_label, n_scenes[name], bases, {}, caps[name], run_seeds, rs, init)
            merged = merge_queue(od, sc, init["n"])
            need = targets[name] - sum(init["n"].values())
            tb = projected_table(init, sc, merged, need, fam_info)
            key = (round(tb["max_family_share"], 2), -tb["fresh_families"], -tb["fresh_item_share"], k)
            if best is None or key < best[0]:
                best = (key, sc, od, st, merged, tb, k)
        _, sc, od, st, merged, tb, k = best
        clash = set(sc) & old_ids
        if clash:
            raise RuntimeError(f"new scene ids collide with existing plan ids: {sorted(clash)[:5]}")
        all_new.update(sc)
        order_by_set[name] = merged
        st["chosen_try"] = k
        st["need_new_accepted_plate_scenes"] = max(targets[name] - sum(init["n"].values()), 0)
        st["started_plate_scenes_counted"] = dict(init["n"])
        stats[name] = st
        tables[name] = tb
        id_map[name] = {r: {"new_ids": f"s{bases[r]}-s{bases[r] + n_scenes[name] - 1}", "id_offset": a.id_offset,
                            "replaces": a.replaces or f"s{bases0[r]}-s{bases0[r] + OLD_N[name] - 1} (only the ones that had not started; started scenes keep their ids)"} for r in RECIPES}
    q = queue_lines_plate(order_by_set, all_new, a.n0)
    plan = {"seed": 0, "scenes": {**old_plan["scenes"], **all_new}}
    (out / "plan.json").write_text(json.dumps(plan, indent=0))
    (out / "queue_new.jsonl").write_text("\n".join(q) + "\n")
    started_by = {}
    for x in started:
        started_by.setdefault(x["set"], Counter())[f"{x['dish']}/{x['state']}"] += 1
    st_all = {"targets_plate_scenes": targets, "caps": caps, "id_offset": a.id_offset, "sets_planned": plan_sets, "seed_tries": {"confirm": a.seed_tries, "other": a.seed_tries_other}, "stats": stats, "projected_tables": tables,
              "started_scenes_by_set": {s: dict(c) for s, c in started_by.items()}, "n_new_scenes": len(all_new), "n_old_scenes": len(old_plan["scenes"])}
    (out / "plateonly_stats.json").write_text(json.dumps(st_all, indent=1))
    (out / "id_map.json").write_text(json.dumps(id_map, indent=1))
    (out / "plateability.json").write_text(json.dumps(plateability(usable, fam_info, cat_split), indent=1))
    for name, tb in tables.items():
        print(f"{name}: need {stats[name]['need_new_accepted_plate_scenes']} more accepted plate scenes; projected set {tb['scenes']} scenes, {tb['items']} items, {tb['families']} families "
              f"({tb['fresh_families']} fresh = {tb['fresh_item_share']:.2f} of items), max family share {tb['max_family_share']:.3f}; try {stats[name]['chosen_try']}")
    print("new scenes", len(all_new), "queue lines", len(q), "first", q[0][:150])


def main() -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("plan")
    for k in ("pool", "split", "split-v1", "cache", "old-plan", "old-queue", "manifest", "claimed", "out-dir"):
        p.add_argument("--" + k, required=True)
    p.add_argument("--targets", default="confirm=200,val=100,train=300")
    p.add_argument("--sets", default="confirm,val,train", help="sets to (re)plan; the others stay as they are in the live queue / plan")
    p.add_argument("--id-offset", type=int, default=ID_OFFSET, help="new ids = old base + this (200 for the first plate-only plan, 400 for the second)")
    p.add_argument("--n0", type=int, default=1000, help="first `n` of the new queue lines")
    p.add_argument("--replaces", default=None, help="text for id_map.json: which ids the new ones replace")
    p.add_argument("--n-confirm", type=int, default=115, help="new plate scenes per recipe")
    p.add_argument("--n-val", type=int, default=58)
    p.add_argument("--n-train", type=int, default=170)
    p.add_argument("--cap", type=float, default=0.10)
    p.add_argument("--cap-other", type=float, default=0.12)
    p.add_argument("--seed-tries", type=int, default=12, help="draws tried for CONFIRM (best by max family share, then fresh coverage)")
    p.add_argument("--seed-tries-other", type=int, default=3, help="draws tried for val / train (not started automatically)")
    a = ap.parse_args()
    {"plan": cmd_plan}[a.cmd](a)


if __name__ == "__main__":
    main()
