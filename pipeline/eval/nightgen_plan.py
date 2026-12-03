"""Overnight generation plan: category-level train / val / held-out split of the MetaFood3D mesh pool, per-scene plan, interleaved queue.

    python -m eval.nightgen_plan --index assets_mf3d.jsonl --texstats texture_stats.json --rejects asset_rejects.json --out-dir DIR \
        [--n-total 1000] [--seed 20261202] [--eval-dirs SCANS_DIR ...]

Writes into DIR: SPLIT.json (every mesh: split, status, shape kind; categories per split; eval-scene overlap), assets_{train,val,test}.jsonl
(the generator's --assets files, one per split: a scene can only serve meshes of its own split), plan.json (segbench plan format, read by
`synth.batch --mesh-plan`, every scene incl. the sparse ones), queue.jsonl (generation order, see below).

Split unit = food category (plus a few merged families so near-identical foods never straddle the split: chicken, tomato, potato), stratified by a
shape kind derived from the mesh extents (floret / flat / piece / elongated / bulky; a heuristic, not a MetaFood3D label), about 70 / 15 / 15.
Meshes rejected (asset_rejects.json) or down-ranked (not generated tonight) keep the split of their category when it has one, else "none".

Scene ids: train s91NNNN, val s92NNNN, held-out test s93NNNN. Strata (mixed, duplicates, lookalike = crowded layout in contact; sparse = the 7 mm layout)
x dish (plate, bowl) cycle inside each split. Queue order: 60 test and 60 val alternately, then blocks of 10 (8 train, 1 val, 1 test), so any prefix
is balanced over strata and the held-out / val sets fill first. Uses synth.segbench_plan helpers; nothing in the generator changes.
"""
from __future__ import annotations

import argparse
import itertools
import json
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

from synth import mesh_place as mp
from synth import segbench_plan as sp

FAMILIES = [{"Chicken_Nugget", "Chicken_breast", "Chicken_tender", "Chicken_wings"}, {"Tomato", "Tomato_slice"}, {"Baked_Potato", "Sweet Potato"}]
FLORET = ("broccoli", "cauliflower")
IDBASE = {"train": 910000, "val": 920000, "test": 930000}
SEEDBASE = {"train": 911, "val": 921, "test": 931}
BUDGET = {"crowded": {"plate": 150.0, "bowl": 90.0}, "sparse": {"plate": 80.0, "bowl": 50.0}}
CYCLE = [("mixed", "plate"), ("duplicates", "bowl"), ("lookalike", "plate"), ("sparse", "bowl"),
         ("mixed", "bowl"), ("duplicates", "plate"), ("lookalike", "bowl"), ("sparse", "plate")]
MAX_ITEMS = 8
FALLBACK: Counter = Counter()


def shape_kind(a: dict) -> str:
    d = sorted(a["extent_m"], reverse=True)
    if a["name"] in FLORET:
        return "floret"
    if d[2] <= 0.03:
        return "flat"
    if float(a["volume_ml"]) < 60:
        return "piece"
    if d[0] / max(d[1], 1e-6) >= 1.6:
        return "elongated"
    return "bulky"


def unit_of(cat: str) -> str:
    for f in FAMILIES:
        if cat in f:
            return "+".join(sorted(f))
    return cat


def alloc(units_by_kind: dict, frac: float, total_target: int) -> dict:
    """largest-remainder quota per kind for one held-out group"""
    q = {k: frac * len(v) for k, v in units_by_kind.items()}
    n = {k: int(x) for k, x in q.items()}
    for k in sorted(q, key=lambda k: q[k] - n[k], reverse=True)[: max(total_target - sum(n.values()), 0)]:
        n[k] += 1
    return n


def split_units(assets: list[dict], seed: int) -> dict:
    kinds = {}
    for a in assets:
        kinds.setdefault(unit_of(a["category"]), shape_kind(a))
    by_kind = defaultdict(list)
    for u, k in sorted(kinds.items()):
        by_kind[k].append(u)
    U = len(kinds)
    tgt = int(round(0.15 * U))
    nt, nv = alloc(by_kind, 0.15, tgt), alloc(by_kind, 0.15, tgt)
    rng = np.random.default_rng(seed)
    out = {}
    for k, us in by_kind.items():
        us = [us[i] for i in rng.permutation(len(us))]
        a, b = nt[k], nv[k]
        for u in us[:a]:
            out[u] = "test"
        for u in us[a:a + b]:
            out[u] = "val"
        for u in us[a + b:]:
            out[u] = "train"
    return out


def feasible(pool: list[dict]) -> bool:
    cats = {a["category"] for a in pool}
    bowl = {a["category"] for a in pool if sp.ok_for(a, "bowl")}
    plate = {a["category"] for a in pool if sp.ok_for(a, "plate")}
    small = [a for a in pool if sp.small(a) and sp.ok_for(a, "bowl")]
    return len(cats) >= 5 and len(bowl) >= 3 and len(plate) >= 5 and len(small) >= 1


def scene_items(rng, pool, use, used_sets, stratum, dish, layout):
    """-> (stratum actually built, list of (asset, copies), colour spread). Falls back to a simpler stratum when the (small) pool cannot build it."""
    budget = BUDGET[layout][dish]
    pl = [a for a in pool if sp.ok_for(a, dish)]
    want = stratum
    for _ in range(3):
        if want == "duplicates":
            sm = [a for a in pl if sp.small(a) and a["_area"] * 2 <= 0.75 * budget]
            if not sm:
                want = "mixed"
                continue
            w = np.array([1 / (1 + use.get(a["id"], 0)) ** 2 for a in sm])
            a0 = sm[int(rng.choice(len(sm), p=w / w.sum()))]
            ncp = int(rng.integers(2, 6))
            while ncp > 2 and a0["_area"] * ncp > 0.75 * budget:
                ncp -= 1
            rest = [a for a in pl if a["category"] != a0["category"] and (dish == "plate" or sp.small(a) or a["_area"] < 20)]
            n_other = int(rng.integers(1, 4))
            others = sp.pick_weighted(rng, rest, use, n_other, budget - a0["_area"] * ncp)
            twins = [a for a in pl if a["category"] == a0["category"]]
            items = [(a0, ncp)] if len(twins) < 2 else [(a0, ncp - ncp // 2), (twins[int(rng.integers(len(twins)))], ncp // 2)]
            items += [(a, 1) for a in others]
            if len(others) >= 1:
                break
            want = "mixed"
        elif want == "lookalike":
            grp, spread = None, None
            for k_try, max_de in itertools.product((4, 3, 2) if dish == "bowl" else (4, 3), (14, 18, 22, 28, 36, 50)):
                try:
                    grp, spread = sp.lookalike_set(rng, pl, use, k_try, budget, max_de, used_sets)
                    used_sets.add(frozenset(g["id"] for g in grp))
                    break
                except ValueError as e:
                    FALLBACK[("lookalike_err", dish, k_try, str(e)[:50])] += 1
                    continue
            if grp is None:
                used_sets.clear()
                try:
                    grp, spread = sp.lookalike_set(rng, pl, use, 3, budget, 50, used_sets)
                except ValueError:
                    want = "mixed"
                    continue
            items = [(a, 1) for a in grp]
            break
        elif want == "sparse":
            kmax = 6 if dish == "plate" else 4
            k = int(rng.integers(2, kmax + 1))
            got = sp.pick_weighted(rng, [a for a in pl if a["_area"] <= (0.5 if k < 5 else max(1.3 / k, 0.2)) * budget], use, k, budget)
            items = [(a, 1) for a in got]
            for i, (a, _) in enumerate(items):          # some small foods served as 2 copies
                if sp.small(a) and rng.random() < 0.3 and sum(c for _, c in items) < 6 and a["_area"] * 2 + sum(x["_area"] * c for x, c in items) - a["_area"] <= budget:
                    items[i] = (a, 2)
            if len(items) >= 2:
                break
            want = "mixed"
        else:
            kmax = 7 if dish == "plate" else 5
            k = int(rng.integers(3 if dish == "plate" else 2, kmax + 1))
            items = []
            for cap in ((0.45 if k < 5 else max(1.3 / k, 0.2)), 0.45, 0.6, 1.0):                   # small pools: allow bigger single foods before giving up on a mix
                for _ in range(40):
                    got = sp.pick_weighted(rng, [a for a in pl if a["_area"] <= cap * budget], use, k, budget)
                    if len(got) >= 2:
                        break
                if len(got) >= 2:
                    items = [(a, 1) for a in got]
                    break
            if len(items) < 2:                             # one food served as 2-3 copies
                one = [a for a in pl if a["_area"] * 2 <= budget]
                if one:
                    a0 = one[int(rng.integers(len(one)))]
                    items = [(a0, 2 if a0["_area"] * 3 > budget else int(rng.integers(2, 4)))]
            if len(items) >= 1 and sum(c for _, c in items) >= 2:
                break
    else:
        raise RuntimeError(f"no scene for {stratum}/{dish}")
    spread = max((sp.de(x["lab"], y["lab"]) for (x, _), (y, _) in itertools.combinations(items, 2)), default=0.0)
    tot = sum(c for _, c in items)
    while tot > MAX_ITEMS:                             # never more than 8 pieces
        i = max(range(len(items)), key=lambda j: items[j][1])
        items[i] = (items[i][0], items[i][1] - 1)
        tot -= 1
    items = [(a, c) for a, c in items if c > 0]
    if want != stratum:
        FALLBACK[(stratum, dish, "->", want)] += 1
    return want, items, spread


def build_split(pool: list[dict], split: str, n: int, seed: int) -> tuple[dict, list[str]]:
    rng = np.random.default_rng([seed, 1])
    use: dict[str, int] = {}
    used_sets: set = set()
    scenes, order = {}, []
    for i in range(n):
        planned, dish = CYCLE[i % len(CYCLE)]
        layout = "sparse" if planned == "sparse" else "crowded"
        sid = f"s{IDBASE[split] + i}"
        try:
            got, items, spread = scene_items(rng, pool, use, used_sets, planned, dish, layout)
        except RuntimeError:                               # this pool cannot fill that dish: serve the other one
            dish = "bowl" if dish == "plate" else "plate"
            got, items, spread = scene_items(rng, pool, use, used_sets, planned, dish, layout)
        if got == "sparse":
            layout = "sparse"
        pieces = [{"id": a["id"], "name": a["name"], "category": a["category"]} for a, c in items for _ in range(c)]
        for a, _ in items:
            use[a["id"]] = use.get(a["id"], 0) + 1
        scenes[sid] = {"split": split, "stratum": got, "planned_stratum": planned, "dish": dish, "layout": layout, "items": pieces,
                       "hull_area_cm2": round(sum(a["_area"] * c for a, c in items), 1), "colour_spread_dE": round(spread, 1),
                       "seed": SEEDBASE[split]}
        order.append(sid)
    return scenes, order


def queue_order(orders: dict, n_first: int = 60) -> list[str]:
    q, ptr = [], {s: 0 for s in orders}

    def take(s):
        if ptr[s] < len(orders[s]):
            q.append(orders[s][ptr[s]])
            ptr[s] += 1
    for _ in range(n_first):
        take("test")
        take("val")
    while any(ptr[s] < len(orders[s]) for s in orders):
        for s in ["train"] * 4 + ["val"] + ["train"] * 4 + ["test"]:
            take(s)
    return q


def eval_overlap(dirs: list[str], asset_split: dict) -> dict:
    out = {}
    for d in dirs:
        for g in sorted(Path(d).glob("s*/gt.json")):
            try:
                its = json.load(open(g))["items"]
            except Exception:
                continue
            sps = sorted({asset_split.get(it.get("asset_id"), "unknown") for it in its})
            out[f"{Path(d).name}/{g.parent.name}"] = {"splits": sps, "n_items": len(its)}
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--index", required=True)
    ap.add_argument("--texstats", required=True)
    ap.add_argument("--rejects", required=True)
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--n-total", type=int, default=1000)
    ap.add_argument("--seed", type=int, default=20261202)
    ap.add_argument("--eval-dirs", nargs="*", default=[])
    a = ap.parse_args()
    out = Path(a.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    usable = sp.prep(a.index, a.texstats, a.rejects, use_downrank=True)     # rejects stay out; down-ranked (dull / dark / oversized) meshes are served, flagged in SPLIT.json
    ok_ids = {x["id"] for x in usable}
    rj = json.load(open(a.rejects))
    rej_ids = {r["id"] for r in rj.get("rejects", [])}
    down_ids = {r["id"] for r in rj.get("downrank", [])}
    rows = [json.loads(l) for l in open(a.index)]
    best = None
    for s in range(a.seed, a.seed + 60):                # deterministic seed search: feasible groups, then the best-supplied smallest group
        us = split_units(usable, s)
        cs = {x["category"]: us[unit_of(x["category"])] for x in usable}
        ps = {k: [x for x in usable if cs[x["category"]] == k] for k in ("train", "val", "test")}
        if not all(feasible(p) for p in ps.values()):
            continue
        score = tuple(min(f(ps[k]) for k in ("val", "test")) for f in (lambda p: len({x["category"] for x in p}), lambda p: len({x["category"] for x in p if sp.ok_for(x, "bowl")}),
                                                                       lambda p: sum(sp.small(x) for x in p), lambda p: len(p)))
        if best is None or score > best[0]:
            best = (score, s, cs, ps)
    if best is None:
        raise RuntimeError("no feasible split")
    _, s, cat_split, pools = best
    n_val = n_test = max(a.n_total * 12 // 100, 60)
    n_train = a.n_total - n_val - n_test
    for k_, p_ in pools.items():
        print(k_, "pool", len(p_), "meshes", len({x["category"] for x in p_}), "categories; bowl-eligible", len({x["category"] for x in p_ if sp.ok_for(x, "bowl")}),
              "plate-eligible", len({x["category"] for x in p_ if sp.ok_for(x, "plate")}), "small", sum(sp.small(x) for x in p_), flush=True)
    sizes = {"train": n_train, "val": n_val, "test": n_test}
    scenes, orders = {}, {}
    for k in ("train", "val", "test"):
        sc, od = build_split(pools[k], k, sizes[k], SEEDBASE[k])
        scenes.update(sc)
        orders[k] = od
    queue = queue_order(orders)
    asset_split, meshes = {}, []
    for r in rows:
        st = ("usable_downranked" if r["id"] in down_ids else "usable") if r["id"] in ok_ids else ("excluded_reject" if r["id"] in rej_ids else "excluded_downrank" if r["id"] in down_ids else "excluded_other")
        spl = cat_split.get(r["category"], "none")
        asset_split[r["id"]] = spl if st.startswith("usable") else f"{spl}(excluded)"
        meshes.append({"id": r["id"], "category": r["category"], "name": r["name"], "split": spl, "status": st, "shape_kind": shape_kind(r),
                       "volume_ml": round(float(r["volume_ml"]), 1)})
    for k in ("train", "val", "test"):
        with open(out / f"assets_{k}.jsonl", "w") as f:
            for r in rows:
                if r["id"] in ok_ids and cat_split[r["category"]] == k:
                    f.write(json.dumps(r) + "\n")
    ov = eval_overlap(a.eval_dirs, {r["id"]: r["split"] if r["status"].startswith("usable") else f"{r['split']}(excluded)" for r in meshes})
    ov_sum = Counter(",".join(v["splits"]) for v in ov.values())
    cats = {k: sorted({x["category"] for x in pools[k]}) for k in pools}
    split = {"seed": s, "rule": "category (families merged) stratified by shape kind, ~70/15/15; held-out = 'test'",
             "counts": {k: {"meshes": len(pools[k]), "categories": len(cats[k]), "kinds": dict(Counter(shape_kind(x) for x in pools[k]))} for k in pools},
             "categories": cats, "families": [sorted(f) for f in FAMILIES], "meshes": meshes,
             "eval_scenes": ov, "eval_scene_split_summary": dict(ov_sum),
             "eval_scenes_heldout_only": sorted(k for k, v in ov.items() if v["splits"] == ["test"])}
    (out / "SPLIT.json").write_text(json.dumps(split, indent=1))
    strata = defaultdict(list)
    for sid, s_ in scenes.items():
        strata[s_["stratum"]].append(sid)
    (out / "plan.json").write_text(json.dumps({"seed": a.seed, "scenes": scenes, "strata": strata}, indent=0))
    with open(out / "queue.jsonl", "w") as f:
        for n_, sid in enumerate(queue):
            s_ = scenes[sid]
            f.write(json.dumps({"n": n_, "sid": sid, "split": s_["split"], "stratum": s_["stratum"], "dish": s_["dish"], "layout": s_["layout"],
                                "seed": s_["seed"], "n_items": len(s_["items"])}) + "\n")
    print("fallbacks", dict(FALLBACK))
    print("split seed", s, json.dumps(split["counts"]))
    print("eval overlap", dict(ov_sum), "heldout-only eval scenes:", len(split["eval_scenes_heldout_only"]))
    for k in pools:
        c = Counter((scenes[s_]["stratum"], scenes[s_]["dish"]) for s_ in orders[k])
        n_it = Counter(len(scenes[s_]["items"]) for s_ in orders[k])
        print(k, "scenes", len(orders[k]), "strata", dict(c), "items/scene", dict(sorted(n_it.items())))
    print("first 12 of queue", [(q_, scenes[q_]["split"], scenes[q_]["stratum"], scenes[q_]["dish"]) for q_ in queue[:12]])


if __name__ == "__main__":
    main()
