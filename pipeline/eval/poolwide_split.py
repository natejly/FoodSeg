"""poolwide step 5: category-level split proposal for the widened pool (SPLIT_v2.json) that keeps every existing assignment.

    python -m eval.poolwide_split assign --pool pool_v2_index.jsonl --split-v1 SPLIT.json --out SPLIT_v2.json [--seed 20261203]
    python -m eval.poolwide_split plan   --pool pool_v2_index.jsonl --split-v2 SPLIT_v2.json --texstats T.json --rejects R.json --out-dir DIR [--n-total N]   (cluster)

`assign`: split unit = category with the nightgen families merged (nightgen_plan.unit_of). Units that SPLIT.json already assigns keep that split.
New units go, in a seeded random order, to the split with the largest deficit against the target shares (train .65 / val .15 / test .20, a little
more held-out than v1's 15 %), measured within the unit's shape kind first (nightgen_plan.shape_kind) so every kind keeps all three groups.
`plan`: with the split fixed, writes the generator inputs exactly as eval.nightgen_plan does (assets_{train,val,test}.jsonl, plan.json, queue.jsonl)
by reusing its builders; needs the meshes (footprints), so it runs on the cluster in the synth env.
"""
from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

from .nightgen_plan import FAMILIES, shape_kind

# v1 families plus the foods added by pool v2 that are near-identical to a family member (so they never straddle the split)
FAMILIES_V2 = [set(f) for f in FAMILIES]
FAMILIES_V2[0] = FAMILIES_V2[0] | {"Chicken_thighs"}
FAMILIES_V2 += [{"Green_Bean", "Green_beans"}, {"Sandwich", "Peanut butter and jelly sandwiches"}, {"Cereal bars", "Nutrition bars"}]


def unit_of(cat: str) -> str:
    for f in FAMILIES_V2:
        if cat in f:
            return "+".join(sorted(f))
    return cat

TARGET = {"train": 0.65, "val": 0.15, "test": 0.20}


def assign_new(existing: dict[str, str], unit_kind: dict[str, str], seed: int, target: dict[str, float] = TARGET) -> dict[str, str]:
    """existing: unit -> split (kept). unit_kind: unit -> shape kind for ALL units. Returns unit -> split for all units."""
    out = dict(existing)
    new = sorted(u for u in unit_kind if u not in existing)
    rng = np.random.default_rng(seed)
    new = [new[i] for i in rng.permutation(len(new))]
    kind_total = Counter(unit_kind.values())
    n_total = len(unit_kind)
    cur_kind = {s: Counter(unit_kind[u] for u, v in out.items() if v == s and u in unit_kind) for s in target}
    cur = {s: sum(1 for u, v in out.items() if v == s and u in unit_kind) for s in target}
    for u in new:
        k = unit_kind[u]
        best = max(target, key=lambda s: (target[s] * kind_total[k] - cur_kind[s][k], target[s] * n_total - cur[s], rng.random()))
        out[u] = best
        cur_kind[best][k] += 1
        cur[best] += 1
    return out


def unit_kinds(rows: list[dict]) -> dict[str, str]:
    kinds: dict[str, str] = {}
    for a in rows:
        kinds.setdefault(unit_of(a["category"]), shape_kind(a))
    return kinds


def summarize(rows: list[dict], cat_split: dict[str, str], v1: dict | None = None) -> dict:
    out: dict = {}
    for s in ("train", "val", "test"):
        ms = [a for a in rows if cat_split[a["category"]] == s]
        cats = sorted({a["category"] for a in ms})
        out[s] = {"meshes": len(ms), "categories": len(cats), "units": len({unit_of(c) for c in cats}),
                  "kinds": dict(Counter(shape_kind(a) for a in ms)), "chicken_categories": sum(c.startswith("Chicken") for c in cats)}
    return out


def v1_unit_split(split_v1: dict) -> dict[str, str]:
    u = {}
    for s, cats in split_v1["categories"].items():
        for c in cats:
            u[unit_of(c)] = s
    return u


def cmd_assign(a) -> None:
    rows = [json.loads(l) for l in open(a.pool) if l.strip()]
    v1 = json.loads(Path(a.split_v1).read_text())
    ex = v1_unit_split(v1)
    uk = unit_kinds(rows)
    units = assign_new({u: s for u, s in ex.items() if u in uk}, uk, a.seed)
    cat_split = {c: units[unit_of(c)] for c in {r["category"] for r in rows}}
    # v1 categories that are in the old SPLIT but have no usable mesh any more keep their entry for completeness
    changed = [c for s, cs in v1["categories"].items() for c in cs if c in cat_split and cat_split[c] != s]
    assert not changed, f"existing assignment changed: {changed}"
    cats = {s: sorted(c for c, v in cat_split.items() if v == s) for s in ("train", "val", "test")}
    meshes = [{"id": r["id"], "category": r["category"], "name": r["name"], "split": cat_split[r["category"]],
               "status": r.get("status", "usable"), "shape_kind": shape_kind(r), "volume_ml": round(float(r["volume_ml"]), 1),
               "origin": r.get("pool", "v1"), "new_category": r["category"] not in {c for cs in v1["categories"].values() for c in cs}} for r in rows]
    v1_counts = v1["counts"]
    out = {"seed": a.seed, "rule": "SPLIT.json assignments kept; new category units to the split with the largest shape-kind-stratified deficit "
           f"(target {TARGET}); families merged as in v1", "base": "SPLIT.json (nightgen v1)",
           "counts": summarize(rows, cat_split), "counts_v1": v1_counts, "categories": cats, "families": [sorted(f) for f in FAMILIES_V2], "meshes": meshes}
    Path(a.out).write_text(json.dumps(out, indent=1))
    print(json.dumps({"v2": out["counts"], "v1": {k: {"meshes": v["meshes"], "categories": v["categories"]} for k, v in v1_counts.items()}}, indent=1))


def cmd_plan(a) -> None:
    from synth import segbench_plan as sp
    from .nightgen_plan import FALLBACK, SEEDBASE, build_split, queue_order
    split = json.loads(Path(a.split_v2).read_text())
    cat_split = {c: s for s, cs in split["categories"].items() for c in cs}
    usable = sp.prep(a.pool, a.texstats, a.rejects, use_downrank=True)
    pools = {k: [x for x in usable if cat_split[x["category"]] == k] for k in ("train", "val", "test")}
    n_val = n_test = max(a.n_total * 12 // 100, 60)
    sizes = {"train": a.n_total - n_val - n_test, "val": n_val, "test": n_test}
    out = Path(a.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    scenes, orders = {}, {}
    for k in ("train", "val", "test"):
        sc, od = build_split(pools[k], k, sizes[k], SEEDBASE[k])
        scenes.update(sc)
        orders[k] = od
        with open(out / f"assets_{k}.jsonl", "w") as f:
            for r in pools[k]:
                r = {x: y for x, y in r.items() if not x.startswith("_") and x != "lab"}
                f.write(json.dumps(r) + "\n")
    queue = queue_order(orders)
    strata = defaultdict(list)
    for sid, s_ in scenes.items():
        strata[s_["stratum"]].append(sid)
    (out / "plan.json").write_text(json.dumps({"seed": 0, "scenes": scenes, "strata": strata}, indent=0))
    with open(out / "queue.jsonl", "w") as f:
        for n_, sid in enumerate(queue):
            s_ = scenes[sid]
            f.write(json.dumps({"n": n_, "sid": sid, "split": s_["split"], "stratum": s_["stratum"], "dish": s_["dish"], "layout": s_["layout"],
                                "seed": s_["seed"], "n_items": len(s_["items"])}) + "\n")
    print({k: (len(v), len({x["category"] for x in v})) for k, v in pools.items()}, "fallbacks", dict(FALLBACK))


def main() -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("assign")
    s.add_argument("--pool", required=True)
    s.add_argument("--split-v1", required=True)
    s.add_argument("--out", required=True)
    s.add_argument("--seed", type=int, default=20261203)
    p = sub.add_parser("plan")
    p.add_argument("--pool", required=True)
    p.add_argument("--split-v2", required=True)
    p.add_argument("--texstats", required=True)
    p.add_argument("--rejects", required=True)
    p.add_argument("--out-dir", required=True)
    p.add_argument("--n-total", type=int, default=1000)
    a = ap.parse_args()
    (cmd_assign if a.cmd == "assign" else cmd_plan)(a)


if __name__ == "__main__":
    main()
