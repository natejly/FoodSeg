"""TRAIN development set (docs/TRAIN_DEV.md section 1): which of the 340 planned, not yet started train plate scenes are generated FIRST, chosen for FOOD DIVERSITY (many families, no family dominating), not for volume.

Plan metadata only: the nightgen2 plan (`results/poolwide/ng2/plateonly/plan_new_scenes.json`: per scene recipe, stratum, layout, items with mesh id and family) and the planned queue
(`queue_new.jsonl`, whose train lines are byte-identical to the live queue's train lines).  No image, no scan, no method output; CONFIRM scenes are never read (only the train lines of the queue are used).

THE RULE (all constants are arguments, the defaults are the ones used):
  universe   the 340 unstarted train plate scenes (170 recipe v1 + 170 recipe v2; strata mixed / duplicates / lookalike / sparse, 42-43 each per recipe).
  choose     N = 150 of them, such that
             (1) recipe balance: 75 v1 + 75 v2;  (2) every recipe x stratum cell has 18 or 19 scenes (the strata keep their 25 % shares);
             (3) family cap: no family has more than CAP = 5 % of the items of the chosen scenes (the even share of 29 families is 3.4 %);
             (4) among those, maximise  sum_family ln(1 + items of the family)  +  0.02 * (number of distinct meshes used).
             The first term is concave, so an item of a rare family is worth more than an item of a frequent one: the optimum raises the smallest families to everything the plan offers
             (families the plan can place only in a handful of scenes get all of them) and takes the surplus from the families that the plan draws most often.  Solved EXACTLY (mixed-integer
             program, scipy / HiGHS; the ln term is a piecewise-linear epigraph exact at the integers), status "optimal" is recorded.
  order      queue order of all 340 lines: the 150 chosen first, then the 190 others as a reserve for QA rejects, dead scenes and the scenes in flight when the target is reached.  Chosen scenes: the 8 cells in a fixed
             interleaved rotation (so every prefix has both recipes and all strata), inside a cell the scene that keeps every family's progress n_f / N_f closest to the overall progress.  Reserve: the same
             rotation, inside a cell the scene with the largest marginal gain of the objective given the chosen set (scenes that would break the cap go last).

Commands (CPU, local):
  select  --plan P --queue Q --split S [--valcap-summary V] --out DIR      solve, write DIR/{selection.json, train_queue_order.txt, family_table_plan.md, split_check.json}
  verify  --selection DIR/selection.json --plan P --queue Q --split S      recompute every number of selection.json from the plan only (no solver), exit 1 on a mismatch
"""
from __future__ import annotations

import argparse
import collections
import json
import math
import sys
from pathlib import Path

import numpy as np

N_DEFAULT, CAP_DEFAULT, LAM_MESH_DEFAULT = 150, 0.05, 0.02
CELL_ROTATION = [("v1", "mixed"), ("v2", "duplicates"), ("v1", "lookalike"), ("v2", "sparse"),
                 ("v2", "mixed"), ("v1", "duplicates"), ("v2", "lookalike"), ("v1", "sparse")]
STRATA = ("mixed", "duplicates", "lookalike", "sparse")


# ------------------------------------------------------------------------------------------------------------------------ data
def load_universe(plan_path, queue_path, set_name: str = "train") -> list[dict]:
    """The scenes of `set_name` in queue order: sid, recipe, stratum, layout, queue position, items (mesh id, family).  Only the lines of that set are looked at."""
    plan = json.loads(Path(plan_path).read_text())["scenes"]
    out: list[dict] = []
    for ln in Path(queue_path).read_text().splitlines():
        if not ln.strip() or f'"set": "{set_name}"' not in ln:
            continue
        r = json.loads(ln)
        if r.get("set") != set_name:
            continue
        p = plan[r["sid"]]
        if p.get("set") != set_name or p.get("dish") != "plate":
            raise ValueError(f"{r['sid']}: plan says set {p.get('set')!r} dish {p.get('dish')!r}")
        out.append({"sid": r["sid"], "recipe": p["recipe"], "stratum": p["stratum"], "layout": p["layout"], "n_items": len(p["items"]),
                    "items": [{"id": it["id"], "family": it["family"]} for it in p["items"]]})
    for i, s in enumerate(out):
        s["qpos"] = i
    return out


class Model:
    """Count matrices of a universe: C[s, f] items of family f in scene s, MM[s, m] 1 when scene s uses mesh m."""

    def __init__(self, universe: list[dict]):
        self.u = universe
        self.sids = [s["sid"] for s in universe]
        self.fams = sorted({it["family"] for s in universe for it in s["items"]})
        self.meshes = sorted({it["id"] for s in universe for it in s["items"]})
        fi = {f: i for i, f in enumerate(self.fams)}
        mi = {m: i for i, m in enumerate(self.meshes)}
        S, F, M = len(universe), len(self.fams), len(self.meshes)
        self.C, self.MM, self.K = np.zeros((S, F)), np.zeros((S, M)), np.zeros(S)
        for j, s in enumerate(universe):
            for it in s["items"]:
                self.C[j, fi[it["family"]]] += 1
                self.MM[j, mi[it["id"]]] = 1
                self.K[j] += 1
        self.cell = [(s["recipe"], s["stratum"]) for s in universe]
        self.recipe = [s["recipe"] for s in universe]


# ------------------------------------------------------------------------------------------------------------------------ the optimum
def solve(model: Model, n: int = N_DEFAULT, cap: float = CAP_DEFAULT, lam_mesh: float = LAM_MESH_DEFAULT, time_limit: float = 600.0, kmax: int | None = None) -> dict:
    """The exact optimum of the rule in the module docstring.  Returns {"selected": [sids], "status", "objective", "mip_gap"}; raises when the program is infeasible (the cap is too tight for the plan)."""
    from scipy.optimize import Bounds, LinearConstraint, milp
    from scipy.sparse import lil_matrix

    S, F, M = len(model.sids), len(model.fams), len(model.meshes)
    kmax = kmax or int(min(model.C.sum(0).max(), cap * np.sort(model.K)[::-1][:n].sum()) + 2)      # n_f never exceeds this (the cap on the largest possible item total, or everything the plan has)
    cells = collections.defaultdict(list)
    for j, c in enumerate(model.cell):
        cells[c].append(j)
    nv = S + F + M
    cobj = np.zeros(nv)
    cobj[S:S + F] = -1.0
    cobj[S + F:] = -lam_mesh
    rows: list[dict] = []
    lo: list[float] = []
    hi: list[float] = []

    def add(d, a, b):
        rows.append(d)
        lo.append(a)
        hi.append(b)
    add({j: 1.0 for j in range(S)}, n, n)
    base, extra = divmod(n, len(cells))
    for c, v in cells.items():
        add({j: 1.0 for j in v}, base, base + (1 if extra else 0))
    for r in sorted({c[0] for c in cells}):
        add({j: 1.0 for j in range(S) if model.recipe[j] == r}, n // 2, n - n // 2)
    for f in range(F):          # family share cap: sum_s (C[s,f] - cap * K[s]) x_s <= 0
        add({j: model.C[j, f] - cap * model.K[j] for j in range(S) if model.C[j, f] - cap * model.K[j] != 0}, -np.inf, 0.0)
    for f in range(F):          # z_f <= ln(1 + k) + (ln(2 + k) - ln(1 + k)) * (n_f - k): the concave epigraph, exact at the integers
        for k in range(kmax):
            a = math.log(2 + k) - math.log(1 + k)
            d = {S + f: 1.0}
            for j in range(S):
                if model.C[j, f]:
                    d[j] = d.get(j, 0.0) - a * model.C[j, f]
            add(d, -np.inf, math.log(1 + k) - a * k)
    for m in range(M):          # y_m <= number of chosen scenes that use mesh m
        d = {S + F + m: 1.0}
        for j in range(S):
            if model.MM[j, m]:
                d[j] = -1.0
        add(d, -np.inf, 0.0)
    A = lil_matrix((len(rows), nv))
    for i, d in enumerate(rows):
        for j, v in d.items():
            A[i, j] = v
    integrality = np.zeros(nv)
    integrality[:S] = 1
    ub = np.concatenate([np.ones(S), np.full(F, np.inf), np.ones(M)])
    res = milp(cobj, constraints=LinearConstraint(A.tocsr(), lo, hi), integrality=integrality, bounds=Bounds(np.zeros(nv), ub),
               options={"time_limit": time_limit, "disp": False, "mip_rel_gap": 1e-6})
    if res.x is None:
        raise RuntimeError(f"no selection found: {res.message}")
    x = np.round(res.x[:S]).astype(int)
    sel = [model.sids[j] for j in range(S) if x[j]]
    return {"selected": sel, "status": "optimal" if res.status == 0 else f"not proven optimal: {res.message}", "objective": float(-res.fun),
            "mip_gap": float(getattr(res, "mip_gap", float("nan")))}


# ------------------------------------------------------------------------------------------------------------------------ statistics (recomputed from the plan, no solver)
def family_counts(universe: list[dict], sids) -> collections.Counter:
    by = {s["sid"]: s for s in universe}
    c: collections.Counter = collections.Counter()
    for sid in sids:
        for it in by[sid]["items"]:
            c[it["family"]] += 1
    return c


def stats(universe: list[dict], sids) -> dict:
    by = {s["sid"]: s for s in universe}
    c = family_counts(universe, sids)
    n = sum(c.values())
    p = np.array([v / n for v in c.values()])
    cells = collections.Counter((by[s]["recipe"], by[s]["stratum"]) for s in sids)
    return {"scenes": len(list(sids)), "items": n, "families": len(c), "max_family": max(c, key=c.get) if c else None, "max_share": (max(c.values()) / n) if n else None,
            "min_items": min(c.values()) if c else None, "effective_families": float(math.exp(-(p * np.log(p)).sum())) if n else None,
            "meshes": len({it["id"] for s in sids for it in by[s]["items"]}), "recipes": dict(collections.Counter(by[s]["recipe"] for s in sids)),
            "strata": dict(collections.Counter(by[s]["stratum"] for s in sids)), "cells": {f"{r}/{t}": v for (r, t), v in sorted(cells.items())}}


def check_rule(universe: list[dict], selected, n: int, cap: float) -> dict:
    """Does `selected` obey the hard constraints of the rule?  Pure recomputation."""
    st = stats(universe, selected)
    recipe_ok = all(v == n // 2 for v in st["recipes"].values()) and len(st["recipes"]) == 2
    base, extra = divmod(n, 8)
    cells_ok = len(st["cells"]) == 8 and all(base <= v <= base + (1 if extra else 0) for v in st["cells"].values())
    return {"n_ok": len(set(selected)) == len(list(selected)) == n, "recipe_balance_ok": recipe_ok, "cells_ok": cells_ok, "cap_ok": st["max_share"] <= cap + 1e-12,
            "all_families_present": st["families"] == len({it["family"] for s in universe for it in s["items"]}), "stats": st}


# ------------------------------------------------------------------------------------------------------------------------ order
def order_selected(model: Model, selected: list[str]) -> list[str]:
    """The chosen scenes in a stratified order: cells in CELL_ROTATION; inside the cell the scene that leaves every family's progress n_f / N_f closest to the overall progress (chi-square like)."""
    idx = {s: j for j, s in enumerate(model.sids)}
    sel = [idx[s] for s in selected]
    final = model.C[sel].sum(0)
    left: dict = collections.defaultdict(list)
    for j in sel:
        left[model.cell[j]].append(j)
    for v in left.values():
        v.sort(key=lambda j: model.sids[j])
    n = np.zeros(model.C.shape[1])
    out: list[int] = []
    rot = [c for c in CELL_ROTATION if c in left]
    k = 0
    while any(left.values()):
        c = rot[k % len(rot)]
        k += 1
        if not left[c]:
            continue
        t = (len(out) + 1) / len(sel)
        best = min(left[c], key=lambda j: (float((((n + model.C[j]) - t * final) ** 2 / np.maximum(final, 1)).sum()), model.sids[j]))
        left[c].remove(best)
        n += model.C[best]
        out.append(best)
    return [model.sids[j] for j in out]


def order_reserve(model: Model, selected: list[str], cap: float) -> list[str]:
    """The scenes that were not chosen, in claim order: the cell rotation again; inside a cell the largest marginal gain of sum ln(1 + n_f) given everything already ordered; scenes that would push a family over
    the cap of the then-current item total come after all the others of their cell."""
    idx = {s: j for j, s in enumerate(model.sids)}
    chosen = {idx[s] for s in selected}
    n = model.C[sorted(chosen)].sum(0).copy()
    left: dict = collections.defaultdict(list)
    for j in range(len(model.sids)):
        if j not in chosen:
            left[model.cell[j]].append(j)
    for v in left.values():
        v.sort(key=lambda j: model.sids[j])
    out: list[int] = []
    rot = [c for c in CELL_ROTATION if c in left]
    k = 0
    while any(left.values()):
        c = rot[k % len(rot)]
        k += 1
        if not left[c]:
            continue
        tot = n.sum()

        def key(j):
            after = n + model.C[j]
            over = bool((after / (tot + model.K[j]) > cap + 1e-12).any())
            gain = float((np.log1p(after) - np.log1p(n)).sum())
            return (over, -gain, model.sids[j])
        best = min(left[c], key=key)
        left[c].remove(best)
        n += model.C[best]
        out.append(best)
    return [model.sids[j] for j in out]


# ------------------------------------------------------------------------------------------------------------------------ split disjointness
def family_of_category(split: dict) -> dict:
    """category -> family name as used by the plan (`+`-joined merged categories, eval.poolwide_split.unit_of)."""
    groups = split.get("families") or []
    m = {}
    for g in groups:
        for c in g:
            m[c] = "+".join(g)
    return m


def split_check(split: dict, universe: list[dict], selected, val_families: list[str] | None = None, assets: list[str] | None = None) -> dict:
    """Disjointness of the train families from the held-out (CONFIRM = split `test`) and the validation families, from SPLIT_v2.json: families, categories, mesh ids; every item of every planned train
    scene and of the chosen ones is a train mesh; the optional list of mesh ids of the generator's train asset file is a subset of the train meshes; the validation families seen in the val manifest
    are not train families."""
    fam_of = family_of_category(split)
    fam = lambda c: fam_of.get(c, c)      # noqa: E731
    meshes = split["meshes"]
    by_split: dict = collections.defaultdict(lambda: {"meshes": set(), "categories": set(), "families": set()})
    for m in meshes:
        d = by_split[m["split"]]
        d["meshes"].add(m["id"])
        d["categories"].add(m["category"])
        d["families"].add(fam(m["category"]))
    splits = sorted(by_split)
    inter = {f"{a}&{b}": {k: sorted(by_split[a][k] & by_split[b][k]) for k in ("meshes", "categories", "families")} for i, a in enumerate(splits) for b in splits[i + 1:]}
    tr = by_split["train"]
    mesh_split = {m["id"]: m["split"] for m in meshes}
    sel = set(selected)
    items_all = [(s["sid"], it) for s in universe for it in s["items"]]
    bad_split = sorted({it["id"] for _, it in items_all if mesh_split.get(it["id"]) != "train"})
    bad_family = sorted({it["family"] for _, it in items_all if it["family"] not in tr["families"]})
    used_fams = {it["family"] for sid, it in items_all if sid in sel}
    out = {"source": "results/poolwide/v2/SPLIT_v2.json (revised 2026-12-03)", "splits": {k: {"meshes": len(v["meshes"]), "categories": len(v["categories"]), "families": len(v["families"])} for k, v in by_split.items()},
           "intersections": inter, "pairwise_disjoint": all(not v for x in inter.values() for v in x.values()),
           "items_planned_not_train_mesh": bad_split, "items_planned_family_not_train": bad_family,
           "chosen_scene_families": sorted(used_fams), "chosen_families_all_train": used_fams <= tr["families"],
           "chosen_families_in_heldout": sorted(used_fams & by_split["test"]["families"]), "chosen_families_in_val_split": sorted(used_fams & by_split["val"]["families"])}
    out["train_families_not_in_the_plan"] = sorted(tr["families"] - {it["family"] for _, it in items_all})
    if val_families is not None:
        out["validation_families_in_val_manifest"] = sorted(val_families)
        out["validation_families_all_in_val_split"] = set(val_families) <= by_split["val"]["families"]
        out["chosen_families_in_validation_families"] = sorted(used_fams & set(val_families))
    if assets is not None:
        out["generator_train_assets"] = {"n": len(assets), "not_train_meshes": sorted({a for a in assets if mesh_split.get(a) != "train"})}
    out["ok"] = bool(out["pairwise_disjoint"] and not bad_split and not bad_family and out["chosen_families_all_train"] and not out["chosen_families_in_heldout"]
                     and not out["chosen_families_in_val_split"] and not out.get("chosen_families_in_validation_families")
                     and (assets is None or not out["generator_train_assets"]["not_train_meshes"]))
    return out


# ------------------------------------------------------------------------------------------------------------------------ report
def family_table_md(universe: list[dict], selected: list[str], families: dict | None = None) -> str:
    by = {s["sid"]: s for s in universe}
    base = [s["sid"] for s in universe[:len(selected)]]
    c_sel, c_old, c_all = family_counts(universe, selected), family_counts(universe, base), family_counts(universe, [s["sid"] for s in universe])
    n_sel, n_old = sum(c_sel.values()), sum(c_old.values())
    nm_sel = collections.defaultdict(set)
    sc_sel: collections.Counter = collections.Counter()
    for sid in selected:
        for f in {it["family"] for it in by[sid]["items"]}:
            sc_sel[f] += 1
        for it in by[sid]["items"]:
            nm_sel[it["family"]].add(it["id"])
    L = ["| family | fresh | items (chosen 150) | share | scenes | meshes | items, first 150 of the planned queue order | share | items in all 340 planned scenes |", "|---|---|---|---|---|---|---|---|---|"]
    for f, v in sorted(c_sel.items(), key=lambda kv: (-kv[1], kv[0])):
        fr = "-" if not families else ("yes" if (families.get(f) or {}).get("fresh") else "no")
        L.append(f"| {f} | {fr} | {v} | {100 * v / n_sel:.1f} % | {sc_sel[f]} | {len(nm_sel[f])} | {c_old.get(f, 0)} | {100 * c_old.get(f, 0) / n_old:.1f} % | {c_all[f]} |")
    L.append(f"| **total** | | **{n_sel}** | | | {len({m for v in nm_sel.values() for m in v})} | {n_old} | | {sum(c_all.values())} |")
    return "\n".join(L) + "\n"


def run_select(a) -> int:
    if not a.split:
        raise SystemExit("select needs --split")
    uni = load_universe(a.plan, a.queue)
    model = Model(uni)
    split = json.loads(Path(a.split).read_text())
    res = solve(model, a.n, a.cap, a.lam_mesh, a.time_limit)
    chosen = order_selected(model, res["selected"])
    reserve = order_reserve(model, res["selected"], a.cap)
    ordered = chosen + reserve
    assert sorted(ordered) == sorted(model.sids) and len(ordered) == len(uni)
    vf = None
    if a.valcap_summary and Path(a.valcap_summary).exists():
        vf = sorted(json.loads(Path(a.valcap_summary).read_text())["by_family_status"]["items_by_family"])
    assets = None
    if a.train_assets and Path(a.train_assets).exists():
        assets = [json.loads(x)["id"] for x in Path(a.train_assets).read_text().splitlines() if x.strip()]
    sc = split_check(split, uni, chosen, vf, assets)
    rule = check_rule(uni, chosen, a.n, a.cap)
    before = stats(uni, [s["sid"] for s in uni[:a.n]])
    out = {"rule": __doc__.split("THE RULE", 1)[1].split("Commands", 1)[0].strip(), "parameters": {"n": a.n, "cap": a.cap, "lam_mesh": a.lam_mesh}, "solver": {k: res[k] for k in ("status", "objective", "mip_gap")},
           "chosen": chosen, "reserve": reserve, "queue_order": ordered, "stats_chosen": rule["stats"], "stats_planned_queue_order_first_n": before, "checks": {k: v for k, v in rule.items() if k != "stats"},
           "stats_all_340": stats(uni, [s["sid"] for s in uni]), "split_ok": sc["ok"]}
    d = Path(a.out)
    d.mkdir(parents=True, exist_ok=True)
    (d / "selection.json").write_text(json.dumps(out, indent=1, sort_keys=True) + "\n")
    (d / "train_queue_order.txt").write_text("".join(s + "\n" for s in ordered))
    fam_json = json.loads(Path(a.families).read_text()) if a.families and Path(a.families).exists() else None
    (d / "family_table_plan.md").write_text(family_table_md(uni, chosen, fam_json))
    (d / "split_check.json").write_text(json.dumps(sc, indent=1, sort_keys=True) + "\n")
    print(f"status {res['status']}; chosen {len(chosen)}; checks {out['checks']}; split ok {sc['ok']}")
    print("chosen:", {k: v for k, v in rule["stats"].items() if k in ("items", "families", "max_family", "max_share", "min_items", "effective_families", "meshes")})
    print("planned queue order, first n:", {k: v for k, v in before.items() if k in ("items", "families", "max_family", "max_share", "min_items", "effective_families", "meshes")})
    return 0 if rule["n_ok"] and rule["recipe_balance_ok"] and rule["cells_ok"] and rule["cap_ok"] and sc["ok"] and res["status"] == "optimal" else 1


def run_verify(a) -> int:
    uni = load_universe(a.plan, a.queue)
    sel = json.loads(Path(a.selection).read_text())
    n, cap = sel["parameters"]["n"], sel["parameters"]["cap"]
    chosen, reserve, order = sel["chosen"], sel["reserve"], sel["queue_order"]
    problems = []
    if sorted(order) != sorted(s["sid"] for s in uni):
        problems.append("queue_order is not a permutation of the universe")
    if order != chosen + reserve:
        problems.append("queue_order != chosen + reserve")
    rule = check_rule(uni, chosen, n, cap)
    for k in ("n_ok", "recipe_balance_ok", "cells_ok", "cap_ok", "all_families_present"):
        if not rule[k]:
            problems.append(f"rule check failed: {k}")
    if json.loads(json.dumps(rule["stats"])) != sel["stats_chosen"]:
        problems.append("stats_chosen differ from the recomputation")
    if json.loads(json.dumps(stats(uni, [s["sid"] for s in uni[:n]]))) != sel["stats_planned_queue_order_first_n"]:
        problems.append("stats of the planned queue order differ from the recomputation")
    print("PASS" if not problems else "FAIL: " + "; ".join(problems))
    return 1 if problems else 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    for name in ("select", "verify"):
        p = sp.add_parser(name)
        p.add_argument("--plan", required=True)
        p.add_argument("--queue", required=True)
        p.add_argument("--split", default=None)
        if name == "select":
            p.add_argument("--out", required=True)
            p.add_argument("--n", type=int, default=N_DEFAULT)
            p.add_argument("--cap", type=float, default=CAP_DEFAULT)
            p.add_argument("--lam-mesh", type=float, default=LAM_MESH_DEFAULT)
            p.add_argument("--time-limit", type=float, default=900.0)
            p.add_argument("--valcap-summary", default=None)
            p.add_argument("--train-assets", default=None, help="the generator's plan/assets_train.jsonl (one JSON object per line with an `id`)")
            p.add_argument("--families", default=None, help="plan/families.json (adds the fresh column)")
        else:
            p.add_argument("--selection", required=True)
    a = ap.parse_args(argv)
    return run_select(a) if a.cmd == "select" else run_verify(a)


if __name__ == "__main__":
    sys.exit(main())
