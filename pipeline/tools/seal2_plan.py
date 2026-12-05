"""CONFIRM-2 plan (docs/CONFIRM2_CAPTURE.md section 1): the scene plan of the NEW sealed plate set.

The planner of the first sealed set is run once more, UNCHANGED: `eval.poolwide_ng2_plate.cmd_plan` (which uses `eval.poolwide_ng2_plan`, `eval.nightgen_plan.scene_items`, `synth.segbench_plan`) for the CONFIRM set only,
on the same inputs (pool v2 index, SPLIT_v2b = the held-out pool of 135 meshes / 33 categories / 27 families, the mesh prep cache, SPLIT_v1), with the same parameters (plates only, the four strata cycling on plates, recipes v1 / v2
drawn jointly and alternating in the queue, usage-weighted draw so that FAMILIES are equally likely, family cap 10 %, best of 12 planner draws by maximum family share, then fresh coverage).  What differs, and only that:

  * the START STATE is empty: the first sealed set was planned in layers on top of the plate scenes that had already started; this plan is made in one piece for CONFIRM-2 alone,
  * the scene ids: recipe v1 s996000.. , recipe v2 s997000.. (the first sealed set: s990000-s991999; every id of every earlier set and plan is below s996000: checked, `disjointness.json`),
  * the render seeds: 997 (v1) and 998 (v2); a retried scene uses seed + 1000 (1997 / 1998) as in the chain (the first sealed set: 991 / 992, 1991 / 1992),
  * the planner's own rng seeds: 4997 / 4998 (* 100 + try), the first sealed set used 4991 / 4992.

The module only patches two module-level constants of the planner (`poolwide_ng2_plan.SETS["confirm"]`, `poolwide_ng2_plate.PLAN_SEED["confirm"]`) for the duration of the call and restores them; no planner code is copied or edited.
Nothing here looks at an image or at a method output: plan / manifest / queue metadata only.

    python -m tools.seal2_plan --out-dir DIR --pool pool_v2_index.jsonl --split SPLIT_v2b.json --split-v1 SPLIT_v1.json --cache prep_cache.json --families families.json --assets assets_confirm.jsonl \
        [--n-per-recipe 150] [--target 260] [--tries 12] [--used-queues Q.jsonl ...] [--used-manifests M.jsonl ...] [--used-ids ids.txt ...]

Outputs in DIR: plan.json (the new scenes only), queue.jsonl (one line per scene, the order in which the chain claims them: recipes alternate), families.json / assets_confirm.jsonl / SPLIT_v1.json / SPLIT_v2b.json (copies of the inputs,
sha256 recorded), plateonly_stats.json (planner statistics and the projected family table of the first `target` scenes), id_map.json, plateability.json, seal2_plan_meta.json (parameters, input / output hashes, counts per recipe
and stratum), disjointness.json (the ids and seeds checked against every earlier queue / plan / manifest / id list given).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import sys
import tempfile
from collections import Counter
from pathlib import Path
from types import SimpleNamespace

SET = "confirm"
SPLIT_LABEL = "test"
BASES = {"v1": 996000, "v2": 997000}
RUN_SEEDS = {"v1": 997, "v2": 998}
PLAN_SEEDS = {"v1": 4997, "v2": 4998}
ID_RANGE = (996000, 998000)                 # reserved for CONFIRM-2: s996000-s997999 (planned: s996000-s996149 and s997000-s997149)
ATTEMPT_SEED_STEP = 1000                    # the chain's retry seed = seed + 1000 x attempt (ng2_worker.sbatch gen_one)
CAP = 0.10                                  # family cap of the CONFIRM plan (poolwide_ng2_plate: --cap default 0.10)
TRIES = 12                                  # --seed-tries default of poolwide_ng2_plate (CONFIRM)


def sha256(p) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def sid_num(sid: str) -> int:
    return int(str(sid).lstrip("s"))


def ids_in(path) -> set[str]:
    """Scene ids (sNNNNNN) mentioned anywhere in a text / json / jsonl file."""
    return set(re.findall(r"\bs\d{6}\b", Path(path).read_text(errors="replace")))


def seeds_in_queue(path) -> set[int]:
    out = set()
    for ln in Path(path).read_text().splitlines():
        if not ln.strip():
            continue
        try:
            r = json.loads(ln)
        except ValueError:
            continue
        for k in ("seed", "seed_arg"):
            if isinstance(r.get(k), int):
                out.add(int(r[k]))
    return out


def disjointness(new_ids: set[str], run_seeds: dict, used_queues: list, used_manifests: list, used_id_files: list) -> dict:
    """The new ids and render seeds against every earlier id / seed given.  `ok` iff no id is in use, every id is inside ID_RANGE, and neither a seed nor its retry seeds are in use."""
    used_ids: set[str] = set()
    used_seeds: set[int] = set()
    sources = []
    for p in list(used_queues) + list(used_manifests):
        if not Path(p).exists():
            sources.append({"file": str(p), "missing": True})
            continue
        i = ids_in(p)
        s = seeds_in_queue(p)
        used_ids |= i
        used_seeds |= s
        sources.append({"file": str(p), "n_ids": len(i), "n_seeds": len(s)})
    for p in used_id_files:
        if not Path(p).exists():
            sources.append({"file": str(p), "missing": True})
            continue
        i = ids_in(p)
        used_ids |= i
        sources.append({"file": str(p), "n_ids": len(i)})
    mine_seeds = {s + ATTEMPT_SEED_STEP * a for s in run_seeds.values() for a in (0, 1)}
    used_with_retry = used_seeds | {s + ATTEMPT_SEED_STEP * a for s in used_seeds for a in (0, 1)}
    clash_ids = sorted(new_ids & used_ids)
    outside = sorted(s for s in new_ids if not ID_RANGE[0] <= sid_num(s) < ID_RANGE[1])
    clash_seeds = sorted(mine_seeds & used_with_retry)
    return {"ok": not clash_ids and not outside and not clash_seeds and not any(x.get("missing") for x in sources),
            "new_ids": len(new_ids), "id_range": f"s{ID_RANGE[0]}-s{ID_RANGE[1] - 1}", "ids_in_use_checked": len(used_ids), "ids_in_use_max": (max(used_ids) if used_ids else None),
            "clashing_ids": clash_ids, "ids_outside_reserved_range": outside, "render_seeds": run_seeds, "seeds_incl_retry": sorted(mine_seeds), "seeds_in_use_checked": sorted(used_seeds),
            "clashing_seeds": clash_seeds, "sources": sources}


def run_planner(a, work: Path) -> None:
    """eval.poolwide_ng2_plate.cmd_plan for the CONFIRM set, from an empty start state, with the constants of this module installed for the call."""
    from eval import poolwide_ng2_plan as N
    from eval import poolwide_ng2_plate as PL
    empty_plan, empty_q, empty_m, empty_c = work / "old_plan.json", work / "old_queue.jsonl", work / "manifest.jsonl", work / "claimed.txt"
    empty_plan.write_text(json.dumps({"seed": 0, "scenes": {}}))
    for f in (empty_q, empty_m, empty_c):
        f.write_text("")
    args = SimpleNamespace(pool=a.pool, split=a.split, split_v1=a.split_v1, cache=a.cache, old_plan=str(empty_plan), old_queue=str(empty_q), manifest=str(empty_m), claimed=str(empty_c),
                           out_dir=a.out_dir, targets=f"{SET}={a.target},val=0,train=0", sets=SET, id_offset=0, n0=0, replaces="nothing: a new set (empty start state)", n_confirm=a.n_per_recipe,
                           n_val=0, n_train=0, cap=CAP, cap_other=0.12, seed_tries=a.tries, seed_tries_other=1)
    saved_sets, saved_seed, saved_pl = N.SETS[SET], dict(PL.PLAN_SEED[SET]), PL.plateability
    N.SETS[SET] = (SPLIT_LABEL, dict(BASES), dict(RUN_SEEDS))
    PL.PLAN_SEED[SET] = dict(PLAN_SEEDS)
    if getattr(a, "skip_plateability", False):
        PL.plateability = lambda *x, **k: {"skipped": "tools.seal2_plan --skip-plateability: the per-family plate-eligibility table loads every mesh of the pool (about 20 min, 7 GB) and does not enter the plan; "
                                                      "the first set's table is results/poolwide/ng2/plateonly/plateability.json"}
    try:
        PL.cmd_plan(args)
    finally:
        N.SETS[SET] = saved_sets
        PL.PLAN_SEED[SET] = saved_seed
        PL.plateability = saved_pl


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for k in ("out-dir", "pool", "split", "split-v1", "cache", "families", "assets"):
        ap.add_argument("--" + k, required=True)
    ap.add_argument("--n-per-recipe", type=int, default=150)
    ap.add_argument("--target", type=int, default=270, help="accepted plate scenes the generation chain is asked for (the projected family table covers the first `target` queue lines)")
    ap.add_argument("--tries", type=int, default=TRIES)
    ap.add_argument("--used-queues", nargs="*", default=[], help="queue jsonl files of earlier sets (fields sid, seed)")
    ap.add_argument("--used-manifests", nargs="*", default=[], help="manifest jsonl files of earlier sets (fields scene, seed_arg)")
    ap.add_argument("--used-ids", nargs="*", default=[], help="any file that lists scene ids in use (one per line or inside json)")
    ap.add_argument("--skip-plateability", action="store_true", help="skip the planner's last step (a per-family table that loads every mesh of the pool, about 20 min and 7 GB; it does not enter the plan)")
    ap.add_argument("--post-only", action="store_true", help="the planner already wrote plan.json, queue_new.jsonl, plateonly_stats.json, id_map.json into --out-dir (a run that was stopped in its last step): only copy the inputs and write the meta / disjointness files")
    a = ap.parse_args(argv)
    out = Path(a.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    if not a.post_only:
        with tempfile.TemporaryDirectory() as td:
            run_planner(a, Path(td))
    elif not (out / "plan.json").exists() or not ((out / "queue_new.jsonl").exists() or (out / "queue.jsonl").exists()):
        raise SystemExit("--post-only: plan.json / queue_new.jsonl are missing in " + str(out))
    q = out / "queue_new.jsonl"
    if q.exists():
        shutil.move(str(q), str(out / "queue.jsonl"))
    for src, name in ((a.families, "families.json"), (a.assets, "assets_confirm.jsonl"), (a.split_v1, "SPLIT_v1.json"), (a.split, "SPLIT_v2b.json")):
        shutil.copyfile(src, out / name)
    plan = json.loads((out / "plan.json").read_text())
    lines = [json.loads(ln) for ln in (out / "queue.jsonl").read_text().splitlines() if ln.strip()]
    scenes = plan["scenes"]
    sids = [r["sid"] for r in lines]
    problems = []
    if sorted(sids) != sorted(scenes):
        problems.append("queue and plan do not hold the same scenes")
    if len(lines) != 2 * a.n_per_recipe:
        problems.append(f"queue has {len(lines)} lines, expected {2 * a.n_per_recipe}")
    if any(r["set"] != SET or r["split"] != SPLIT_LABEL or r["dish"] != "plate" for r in lines):
        problems.append("a queue line is not a confirm / test / plate line")
    if any(r["seed"] != RUN_SEEDS[r["recipe"]] for r in lines):
        problems.append("a queue seed differs from the recipe's render seed")
    dj = disjointness(set(sids), RUN_SEEDS, a.used_queues, a.used_manifests, a.used_ids)
    (out / "disjointness.json").write_text(json.dumps(dj, indent=1, sort_keys=True) + "\n")
    stats = json.loads((out / "plateonly_stats.json").read_text())
    tb = (stats.get("projected_tables") or {}).get(SET) or {}
    meta = {"set": SET, "split": SPLIT_LABEL, "bases": BASES, "render_seeds": RUN_SEEDS, "planner_seeds": {r: f"{PLAN_SEEDS[r]} * 100 + try ({a.tries} tries)" for r in PLAN_SEEDS}, "family_cap": CAP,
            "n_per_recipe": a.n_per_recipe, "n_queue_lines": len(lines), "generation_target_accepted_plates": a.target, "start_state": "empty (no scene of any set is counted)",
            "chosen_try": (stats.get("stats") or {}).get(SET, {}).get("chosen_try"),
            "by_recipe": dict(Counter(r["recipe"] for r in lines)), "by_stratum": dict(Counter(r["stratum"] for r in lines)), "by_layout": dict(Counter(r["layout"] for r in lines)),
            "by_recipe_x_stratum": {f"{k[0]}/{k[1]}": v for k, v in sorted(Counter((r["recipe"], r["stratum"]) for r in lines).items())},
            "first_target_lines": {"by_recipe": dict(Counter(r["recipe"] for r in lines[:a.target])), "by_stratum": dict(Counter(r["stratum"] for r in lines[:a.target]))},
            "projected_first_target": {k: tb.get(k) for k in ("scenes", "items", "families", "fresh_families", "fresh_item_share", "max_family_share")},
            "ids": {"v1": f"s{BASES['v1']}-s{BASES['v1'] + a.n_per_recipe - 1}", "v2": f"s{BASES['v2']}-s{BASES['v2'] + a.n_per_recipe - 1}", "reserved": f"s{ID_RANGE[0]}-s{ID_RANGE[1] - 1}"},
            "disjointness_ok": dj["ok"], "problems": problems,
            "sha256": {n: sha256(out / n) for n in ("plan.json", "queue.jsonl", "families.json", "assets_confirm.jsonl", "SPLIT_v1.json", "SPLIT_v2b.json", "plateonly_stats.json")},
            "inputs_sha256": {"pool": sha256(a.pool), "cache": sha256(a.cache)}}
    (out / "seal2_plan_meta.json").write_text(json.dumps(meta, indent=1, sort_keys=True) + "\n")
    print(f"plan: {len(lines)} scenes ({meta['by_recipe']}), strata {meta['by_stratum']}; projected first {a.target}: {meta['projected_first_target']}; disjointness ok {dj['ok']}; problems {problems}")
    return 0 if (dj["ok"] and not problems) else 1


if __name__ == "__main__":
    sys.exit(main())
