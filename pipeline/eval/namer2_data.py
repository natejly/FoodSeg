"""namer2_data: the instance tables the arms read (docs/NAMER2.md 0.2, 0.3) and the coverage order of the paid arms (0.9).

    python3 -I pipeline/eval/namer2_data.py instances [--sets val dev sealed]     data/<set>/instances.jsonl from the fetched A5 files (scripts/nm2_fetch.sh)
    python3 -I pipeline/eval/namer2_data.py plan                                  data/plan_api.jsonl: the paid arms' instances in coverage order (needs the collected kcal_inputs tables)

An instance row holds the instance key, the crop file names (relative to a crops root), the pooled top-10 and top-30 and A5's choice.  Nothing derived from the ground truth.  The coverage plan
uses the GT link of the collector (a5_inst of kcal_inputs.csv) to know which instances belong to FIT scored rows; it is a job-selection file, never read by a prompt builder.
"""
from __future__ import annotations

import argparse
import csv
import json
import random
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from eval import namer2_core as K  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
HOLD_FILE = REPO / "results/frozen2/hold_families.txt"
KCAL_TABLES = {"val": REPO / "results/frozen/val/kcal_inputs.csv", "dev": REPO / "results/frozen/dev/kcal_inputs.csv", "sealed": K.NM2 / "collect/sealed/kcal_inputs.csv"}


def build_instances(sname: str, root: Path | None = None) -> list[dict]:
    """One row per pass-A instance of the T2 capture that A5 named (it has a shortlist and at least one crop)."""
    d = Path(root or K.NM2) / "data" / sname
    lists = json.loads((d / "a5/lists.json").read_text())
    names = json.loads((d / "a5/names.json").read_text())
    retr = json.loads((d / "a5/retrieval.json").read_text())["res"]
    rows = []
    for scene in sorted(lists):
        mp = d / "crops" / scene / "meta.json"
        meta = json.loads(mp.read_text())["instances"] if mp.exists() else {}
        for inst in sorted(lists[scene], key=int):
            views = (meta.get(inst) or {}).get("views") or []
            n = min(len(views), K.MAX_CROPS)
            crops = [f"{scene}/{inst}_{r}_dim.jpg" for r in range(n)]
            if not crops or not all((d / "crops" / c).exists() for c in crops):
                continue
            r = retr.get(scene, {}).get(inst) or {}
            list10 = list(lists[scene][inst])
            list30 = list(r.get("V1") or [])[:30]
            if list30[:len(list10)] != list10:
                list30 = list10 + [x for x in list30 if x not in list10]       # the first ten are the shown list by construction; keep the invariant if a file ever disagrees
            rows.append({"set": sname, "scene": scene, "inst": inst, "crops": crops, "list10": list10, "list30": list30, "a5_name": (names.get(scene) or {}).get(inst)})
    return rows


def hold_families() -> set[str]:
    return {ln.strip() for ln in HOLD_FILE.read_text().splitlines() if ln.strip()}


def fit_rows(tables: dict | None = None) -> dict[str, list[dict]]:
    """Per set the scored FROZEN1 rows of the collector's kcal_inputs with their instance link; `hold` = the row's family is in the HOLD list (sealed only)."""
    hold = hold_families()
    out = {}
    for sname, path in (tables or KCAL_TABLES).items():
        p = Path(path)
        if not p.exists():
            out[sname] = []
            continue
        rows = [r for r in csv.DictReader(open(p)) if r["arm"] == "FROZEN1" and r["role"] == "scored" and r.get("a5_inst")]
        for r in rows:
            r["hold"] = int(sname == "sealed" and r["family"] in hold)
        out[sname] = rows
    return out


def plan_api(seed: int = K.SEED_PILOT, tables: dict | None = None, include_hold: bool = False) -> list[dict]:
    """The coverage order of the paid arms: all of val, all of dev, the sealed FIT instances of the kcal-population plates, then the other sealed FIT plates in a seeded random plate order;
    whole plates together (all instances linked to a FIT scored row of the plate), HOLD instances never, unless `include_hold` (stage 2, AFTER the selection is committed: a last tier `sealed_hold`
    with the instances linked to HOLD rows, plates in sorted order; the runner skips every instance that already has a record).  One row per instance with its tier and plate order."""
    rows = fit_rows(tables)
    plan, order = [], 0
    rng = random.Random(seed)

    def plates(rs):
        by = defaultdict(set)
        for r in rs:
            by[r["scene"]].add(str(r["a5_inst"]))
        return by

    tiers = []
    for sname in ("val", "dev"):
        by = plates([r for r in rows.get(sname, [])])
        tiers.append((sname, sname, sorted(by), by))
    sealed = [r for r in rows.get("sealed", []) if not r["hold"]]
    pop = plates([r for r in sealed if r["kcal_pop"] not in ("", "0")])
    rest = plates([r for r in sealed if r["kcal_pop"] in ("", "0")])
    tiers.append(("sealed", "sealed_pop", sorted(pop), plates([r for r in sealed if r["scene"] in pop])))
    rest_scenes = sorted(rest)
    rng.shuffle(rest_scenes)
    tiers.append(("sealed", "sealed_rest", rest_scenes, rest))
    if include_hold:
        hold_rows = [r for r in rows.get("sealed", []) if r["hold"]]
        by_h = plates(hold_rows)
        tiers.append(("sealed", "sealed_hold", sorted(by_h), by_h))
    for sname, tier, scenes, by in tiers:
        for sc in scenes:
            for inst in sorted(by[sc], key=int):
                plan.append({"set": sname, "scene": sc, "inst": inst, "tier": tier, "plate_order": order})
            order += 1
    return plan


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["instances", "plan"])
    ap.add_argument("--sets", nargs="*", default=list(K.SETS))
    ap.add_argument("--include-hold", action="store_true", help="plan: add the HOLD instances as a last tier (refused unless results/namer2/selection.json exists)")
    a = ap.parse_args(argv)
    if a.cmd == "instances":
        for s in a.sets:
            rows = build_instances(s)
            K.write_jsonl(K.NM2 / "data" / s / "instances.jsonl", rows)
            print(f"{s}: {len(rows)} instances, {sum(len(r['crops']) for r in rows)} crops")
        return 0
    if a.include_hold and not (REPO / "results/namer2/selection.json").exists():
        print("namer2_data: --include-hold is refused: results/namer2/selection.json does not exist (HOLD is touched only after the selection is committed)", file=sys.stderr)
        return 2
    plan = plan_api(include_hold=a.include_hold)
    K.write_jsonl(K.NM2 / "data" / "plan_api.jsonl", plan)
    cnt = defaultdict(int)
    for r in plan:
        cnt[r["tier"]] += 1
    print("plan:", dict(cnt), "plates", len({(r["set"], r["scene"]) for r in plan}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
