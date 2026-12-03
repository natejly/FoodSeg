"""nightgen2 plan: SPLIT_v2b (more fresh families held out), family-balanced scene plans for the CONFIRM / val / train sets, interleaved queue.

    python -m eval.poolwide_ng2_plan placeable --pool pool_v2_index.jsonl --texstats T.json --rejects R.json --out placeable.json          (cluster)
    python -m eval.poolwide_ng2_plan split     --pool pool_v2_index.jsonl --split-v2 SPLIT_v2.json --split-v1 SPLIT.json --placeable placeable.json --out SPLIT_v2b.json
    python -m eval.poolwide_ng2_plan plan      --pool pool_v2_index.jsonl --split SPLIT_v2b.json --split-v1 SPLIT.json --texstats T.json --rejects R.json --out-dir DIR  (cluster)

FAMILY = the split unit of eval.poolwide_split (category, with near-identical foods merged).  FRESH = no category of the family had a usable mesh in the old 51-mesh pool
(SPLIT.json status usable*, any split).  `split`: SPLIT_v2 with every fresh family that the mesh-only placement rules can serve (>= 1 mesh eligible for a plate or a bowl)
moved from train / val to held-out: SPLIT_v2 itself is not changed.  `plan`: three sets x two recipes:
    confirm (held-out meshes only)  s990000.. (recipe v1)  s991000.. (v2)      val  s992000.. / s993000..      train  s994000.. / s995000..
Scene composition reuses eval.nightgen_plan.scene_items unchanged; what changes is WHO is drawn: the usage term of its draw weight is set so that families (not meshes) are
equally likely, and a family whose share of the items planned so far exceeds the cap is left out of the pool of the next scene.
"""
from __future__ import annotations

import argparse
import json
import math
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

from . import nightgen_plan as npl
from .poolwide_split import summarize, unit_of

SETS = {  # name -> (split label in plan.json, id base per recipe, seed per recipe)
    "confirm": ("test", {"v1": 990000, "v2": 991000}, {"v1": 991, "v2": 992}),
    "val": ("val", {"v1": 992000, "v2": 993000}, {"v1": 993, "v2": 994}),
    "train": ("train", {"v1": 994000, "v2": 995000}, {"v1": 995, "v2": 996}),
}
ID_PREFIX = "s99"


# ---------------------------------------------------------------- families, fresh flags
def old_units(split_v1: dict) -> set[str]:
    return {unit_of(m["category"]) for m in split_v1["meshes"] if m["status"].startswith("usable")}


def old_mesh_ids(split_v1: dict) -> set[str]:
    return {m["id"] for m in split_v1["meshes"] if m["status"].startswith("usable")}


def family_table(rows: list[dict], cat_split: dict[str, str], split_v1: dict) -> dict:
    """family -> {split, fresh, categories, n_meshes}"""
    old = old_units(split_v1)
    fam: dict = {}
    for r in rows:
        u = unit_of(r["category"])
        f = fam.setdefault(u, {"split": cat_split[r["category"]], "fresh": u not in old, "categories": set(), "n_meshes": 0})
        f["categories"].add(r["category"])
        f["n_meshes"] += 1
    for f in fam.values():
        f["categories"] = sorted(f["categories"])
    return fam


# ---------------------------------------------------------------- placeable
def _prep_part(index: str, texstats: str, rejects: str) -> list[dict]:
    from synth import segbench_plan as sp
    return sp.prep(index, texstats, rejects, use_downrank=True)


def prepped(pool: str, texstats: str, rejects: str, cache: str | None) -> list[dict]:
    """synth.segbench_plan.prep (loads every mesh for its footprint: ~15 min for 345 scans), cached as json when `cache` is given."""
    if cache and Path(cache).exists():
        return json.loads(Path(cache).read_text())
    import multiprocessing as mp
    import os
    import tempfile
    from concurrent.futures import ProcessPoolExecutor
    lines = [l for l in open(pool) if l.strip()]
    n = min(int(os.environ.get("NG2_PREP_WORKERS", "8")), len(lines))
    tmpd = tempfile.mkdtemp()
    parts = []
    for k in range(n):
        f = os.path.join(tmpd, f"part{k}.jsonl")
        open(f, "w").writelines(lines[k::n])
        parts.append(f)
    with ProcessPoolExecutor(n, mp_context=mp.get_context("fork")) as ex:
        res = list(ex.map(_prep_part, parts, [texstats] * n, [rejects] * n))
    out = [r for part in res for r in part]
    order = {json.loads(l)["id"]: i for i, l in enumerate(lines)}
    out.sort(key=lambda a: order[a["id"]])
    if cache:
        Path(cache).write_text(json.dumps(out))
    return out


def cmd_placeable(a) -> None:
    from synth import segbench_plan as sp
    pool = prepped(a.pool, a.texstats, a.rejects, getattr(a, "cache", None))
    out: dict = {}
    for x in pool:
        o = out.setdefault(x["category"], {"plate": 0, "bowl": 0, "n": 0})
        o["n"] += 1
        o["plate"] += bool(sp.ok_for(x, "plate"))
        o["bowl"] += bool(sp.ok_for(x, "bowl"))
    Path(a.out).write_text(json.dumps(out, indent=1))
    print(len(out), "categories;", sum(1 for v in out.values() if v["plate"] + v["bowl"] == 0), "with no mesh placeable on a plate or a bowl")


# ---------------------------------------------------------------- split v2b
def make_split_v2b(rows: list[dict], split_v2: dict, split_v1: dict, placeable: dict, keep_fresh: list[str] | None = None) -> dict:
    cat_split = {c: s for s, cs in split_v2["categories"].items() for c in cs}
    fam = family_table(rows, cat_split, split_v1)
    keep = set(keep_fresh or [])
    moved = []
    for u, f in sorted(fam.items()):
        pl = sum(placeable.get(c, {}).get("plate", 0) + placeable.get(c, {}).get("bowl", 0) for c in f["categories"])
        if f["fresh"] and f["split"] in ("train", "val") and pl > 0 and u not in keep:
            moved.append({"family": u, "from": f["split"], "categories": f["categories"], "n_meshes": f["n_meshes"]})
            for c in f["categories"]:
                cat_split[c] = "test"
    cats = {s: sorted(c for c, v in cat_split.items() if v == s) for s in ("train", "val", "test")}
    meshes = [dict(m, split=cat_split[m["category"]]) for m in split_v2["meshes"]]
    fam2 = family_table(rows, cat_split, split_v1)
    fresh_test = sorted(u for u, f in fam2.items() if f["split"] == "test" and f["fresh"])
    placeable_fresh = sorted(u for u in fresh_test if sum(placeable.get(c, {}).get("plate", 0) + placeable.get(c, {}).get("bowl", 0) for c in fam2[u]["categories"]) > 0)
    return {"rule": "SPLIT_v2 with every fresh family that can be placed (>= 1 mesh eligible for a plate or a bowl) moved from train / val to held-out; "
                    "fresh = no category of the family had a usable mesh in the old 51-mesh pool (SPLIT.json)",
            "base": "SPLIT_v2.json (not modified)", "moved": moved, "counts": summarize(rows, cat_split), "categories": cats, "families": split_v2["families"],
            "fresh_families_heldout": fresh_test, "fresh_families_heldout_placeable": placeable_fresh,
            "n_fresh_heldout": len(fresh_test), "n_fresh_heldout_placeable": len(placeable_fresh),
            "n_fresh_categories_heldout_placeable": sum(len(fam2[u]["categories"]) for u in placeable_fresh),
            "meshes": meshes}


def cmd_split(a) -> None:
    rows = [json.loads(l) for l in open(a.pool) if l.strip()]
    s2 = json.loads(Path(a.split_v2).read_text())
    s1 = json.loads(Path(a.split_v1).read_text())
    pl = json.loads(Path(a.placeable).read_text())
    out = make_split_v2b(rows, s2, s1, pl, a.keep_fresh)
    Path(a.out).write_text(json.dumps(out, indent=1))
    print(json.dumps({k: out[k] for k in ("counts", "n_fresh_heldout", "n_fresh_heldout_placeable", "n_fresh_categories_heldout_placeable")}, indent=1))
    print("moved:", [m["family"] for m in out["moved"]])


# ---------------------------------------------------------------- balanced plan
def eff_use(pool: list[dict], fam_items: Counter, mesh_items: Counter, fam_of: dict, n_in_fam: Counter) -> dict:
    """usage term u_a of the draw weight 1/(1+u_a)^2 such that a FAMILY is drawn with a weight independent of how many meshes it has:
    (1+u_a)^2 = n_fam * (1+fam_items)^2  (+ a small per-mesh term so the meshes of one family rotate)."""
    return {a["id"]: math.sqrt(n_in_fam[fam_of[a["id"]]]) * (1 + fam_items[fam_of[a["id"]]]) - 1 + 0.5 * mesh_items[a["id"]] for a in pool}


def build_set(pool: list[dict], n: int, seed: int, idbase: int, split_label: str, set_name: str, recipe: str, cap: float, run_seed: int,
              min_items_for_cap: int = 40) -> tuple[dict, list[str], dict]:
    rng = np.random.default_rng([seed, 1])
    fam_of = {a["id"]: unit_of(a["category"]) for a in pool}
    n_in_fam = Counter(fam_of.values())
    fam_items: Counter = Counter()
    mesh_items: Counter = Counter()
    used_sets: set = set()
    scenes, order = {}, []
    capped: Counter = Counter()
    for i in range(n):
        planned, dish = npl.CYCLE[i % len(npl.CYCLE)]
        layout = "sparse" if planned == "sparse" else "crowded"
        sid = f"s{idbase + i}"
        total = sum(fam_items.values())
        feasible_cap = len(n_in_fam) >= math.ceil(1 / cap) + 2          # a cap below 1 / n_families cannot hold
        full = {f for f, c in fam_items.items() if feasible_cap and total >= min_items_for_cap and c / total > cap}
        for f in full:
            capped[f] += 1
        sub = [a for a in pool if fam_of[a["id"]] not in full] or pool
        res = None
        other = "bowl" if dish == "plate" else "plate"
        for pl_, dsh in ((sub, dish), (sub, other), (pool, dish), (pool, other)):     # the cap yields to feasibility
            try:
                res = npl.scene_items(rng, pl_, eff_use(pl_, fam_items, mesh_items, fam_of, n_in_fam), used_sets, planned, dsh, layout)
                dish = dsh
                break
            except RuntimeError:
                continue
        if res is None:
            raise RuntimeError(f"no scene for {planned} in set {set_name}")
        got, items, spread = res
        if got == "sparse":
            layout = "sparse"
        pieces = [{"id": a["id"], "name": a["name"], "category": a["category"], "family": fam_of[a["id"]]} for a, c in items for _ in range(c)]
        for a, c in items:
            fam_items[fam_of[a["id"]]] += c
            mesh_items[a["id"]] += c
        scenes[sid] = {"split": split_label, "set": set_name, "recipe": recipe, "stratum": got, "planned_stratum": planned, "dish": dish, "layout": layout,
                       "items": pieces, "hull_area_cm2": round(sum(a["_area"] * c for a, c in items), 1), "colour_spread_dE": round(spread, 1), "seed": run_seed}
        order.append(sid)
    tot = sum(fam_items.values())
    stats = {"items": tot, "families_used": len(fam_items), "max_family_share": (max(fam_items.values()) / tot) if tot else 0.0,
             "family_items": dict(fam_items), "scenes_with_capped_family": dict(capped)}
    return scenes, order, stats


def queue_lines(orders: dict[str, list[str]], scenes: dict, n_first: dict[str, int]) -> list[str]:
    """CONFIRM first (v1 / v2 scenes alternating), then blocks of 3 train : 1 val (v1 / v2 alternating inside each); every line carries split, set, layout, seed, recipe."""
    def alt(a_: list[str], b_: list[str]) -> list[str]:
        out = []
        for x, y in zip(a_, b_):
            out += [x, y]
        k = min(len(a_), len(b_))
        return out + a_[k:] + b_[k:]
    conf = alt(orders["confirm_v1"], orders["confirm_v2"])
    val = alt(orders["val_v1"], orders["val_v2"])
    train = alt(orders["train_v1"], orders["train_v2"])
    q, vi, ti = list(conf), 0, 0
    while vi < len(val) or ti < len(train):
        for _ in range(3):
            if ti < len(train):
                q.append(train[ti])
                ti += 1
        if vi < len(val):
            q.append(val[vi])
            vi += 1
    out = []
    for n_, sid in enumerate(q):
        s = scenes[sid]
        out.append(json.dumps({"n": n_, "sid": sid, "split": s["split"], "set": s["set"], "stratum": s["stratum"], "dish": s["dish"], "layout": s["layout"],
                               "seed": s["seed"], "n_items": len(s["items"]), "recipe": s["recipe"]}))
    return out


def cmd_plan(a) -> None:
    from synth import segbench_plan as sp
    rows = [json.loads(l) for l in open(a.pool) if l.strip()]
    s1 = json.loads(Path(a.split_v1).read_text())
    sv = json.loads(Path(a.split).read_text())
    cat_split = {c: s for s, cs in sv["categories"].items() for c in cs}
    usable = prepped(a.pool, a.texstats, a.rejects, a.cache)
    pools = {"confirm": [x for x in usable if cat_split[x["category"]] == "test"], "val": [x for x in usable if cat_split[x["category"]] == "val"],
             "train": [x for x in usable if cat_split[x["category"]] == "train"]}
    n_scenes = {"confirm": a.n_confirm, "val": a.n_val, "train": a.n_train}        # per recipe
    caps = {"confirm": a.cap, "val": a.cap_other, "train": a.cap_other}
    out = Path(a.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    scenes, orders, stats = {}, {}, {}
    for name, (split_label, bases, seeds) in SETS.items():
        for rec in ("v1", "v2"):
            best = None
            for k in range(a.seed_tries):               # a few seeds: keep the draw with the smallest maximum family share
                sc, od, st = build_set(pools[name], n_scenes[name], seeds[rec] * 100 + k, bases[rec], split_label, name, rec, caps[name], seeds[rec])
                if best is None or st["max_family_share"] < best[2]["max_family_share"]:
                    best = (sc, od, st)
            scenes.update(best[0])
            orders[f"{name}_{rec}"] = best[1]
            stats[f"{name}_{rec}"] = best[2]
    for name, rows_ in pools.items():
        with open(out / f"assets_{name}.jsonl", "w") as f:
            for r in rows_:
                f.write(json.dumps({x: y for x, y in r.items() if not x.startswith("_") and x != "lab"}) + "\n")
    q = queue_lines(orders, scenes, {})
    (out / "queue.jsonl").write_text("\n".join(q) + "\n")
    (out / "plan.json").write_text(json.dumps({"seed": 0, "scenes": scenes}, indent=0))
    fam_all = family_table([json.loads(l) for l in open(a.pool)], cat_split, s1)
    (out / "families.json").write_text(json.dumps({u: {"split": f["split"], "fresh": f["fresh"], "categories": f["categories"], "n_meshes": f["n_meshes"]}
                                                    for u, f in fam_all.items()}, indent=1))
    (out / "plan_stats.json").write_text(json.dumps(stats, indent=1))
    for k, v in stats.items():
        print(k, "scenes", len(orders[k]), "items", v["items"], "families", v["families_used"], "max family share %.3f" % v["max_family_share"])
    print("queue", len(q), "first", q[0][:140])


def main() -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("placeable")
    for k in ("pool", "texstats", "rejects", "out"):
        p.add_argument("--" + k, required=True)
    p.add_argument("--cache", default=None)
    s = sub.add_parser("split")
    for k in ("pool", "split-v2", "split-v1", "placeable", "out"):
        s.add_argument("--" + k, required=True)
    s.add_argument("--keep-fresh", nargs="*", default=[], help="fresh families to leave in train / val (default: none)")
    q = sub.add_parser("plan")
    for k in ("pool", "split", "split-v1", "texstats", "rejects", "out-dir"):
        q.add_argument("--" + k, required=True)
    q.add_argument("--cache", default=None, help="prep cache json (written by `placeable --cache`)")
    q.add_argument("--n-confirm", type=int, default=115, help="scenes per recipe")
    q.add_argument("--n-val", type=int, default=58)
    q.add_argument("--n-train", type=int, default=170)
    q.add_argument("--cap", type=float, default=0.10)
    q.add_argument("--cap-other", type=float, default=0.12)
    q.add_argument("--seed-tries", type=int, default=6)
    a = ap.parse_args()
    {"placeable": cmd_placeable, "split": cmd_split, "plan": cmd_plan}[a.cmd](a)


if __name__ == "__main__":
    main()
