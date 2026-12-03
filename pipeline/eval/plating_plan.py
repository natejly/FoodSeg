"""Matched tidy / natural benchmark plan (docs/PLATING.md): scenes of the nightgen plan whose meshes all belong to the held-out ("test") and val category groups.

    python -m eval.plating_plan --plan $P/nightgen/plan.json --split-json $P/nightgen/SPLIT.json --assets-dir $P/nightgen --out-dir DIR [--n-val 28 --n-test 28 --seed 98]

The compositions (items, dish kind, layout, stratum) are copied from existing nightgen plan entries (val s92NNNN / s96NNNN, held-out s93NNNN / s97NNNN), balanced
over (split, stratum, dish) cells, and re-issued under fresh ids s980000+ (val) / s985000+ (held-out): no training mesh can be in these scenes and the
ids collide with nothing.  Both arms (tidy = the default MPM settle, natural = `--plating natural`) are generated from this one plan with the same ids,
seeds, dishes and cameras, into two roots; a scene is a pair only when both arms came out of the same placement attempt (checked on the camera poses).

Writes DIR/plan.json (`synth.batch --mesh-plan` format), DIR/pairs.tsv (`sid  split  layout  stratum  dish  n_items  source`), DIR/assets_all.jsonl (the val + held-out
pools, the generator's --assets).  Pure selection: no mesh is read.
"""
from __future__ import annotations

import argparse
import json
from collections import defaultdict
from pathlib import Path

import numpy as np

ID_BASE = {"val": 980000, "test": 985000}
SEED = 981


def select(plan: dict, split_json: dict, n: dict, seed: int) -> list[tuple[str, dict]]:
    """[(new sid, entry)] balanced round-robin over (stratum, dish) cells of each split; only scenes whose items are all meshes of that split."""
    mesh_split = {m["id"]: m["split"] for m in split_json["meshes"]}
    cells: dict[str, dict[tuple, list]] = {"val": defaultdict(list), "test": defaultdict(list)}
    for sid, e in sorted(plan["scenes"].items()):
        sp = e.get("split")
        if sp not in cells:
            continue
        if any(mesh_split.get(it["id"]) != sp for it in e["items"]):
            continue                                                  # defensive: the plan must not mix splits
        cells[sp][(e["stratum"], e["dish"])].append((sid, e))
    out: list[tuple[str, dict]] = []
    rng = np.random.default_rng(seed)
    for sp in ("val", "test"):
        for k in cells[sp]:
            cells[sp][k] = [cells[sp][k][i] for i in rng.permutation(len(cells[sp][k]))]
        keys = sorted(cells[sp])
        chosen: list = []
        ptr = {k: 0 for k in keys}
        while len(chosen) < n[sp] and any(ptr[k] < len(cells[sp][k]) for k in keys):
            for k in keys:
                if ptr[k] < len(cells[sp][k]) and len(chosen) < n[sp]:
                    chosen.append(cells[sp][k][ptr[k]])
                    ptr[k] += 1
        for i, (src, e) in enumerate(chosen):
            out.append((f"s{ID_BASE[sp] + i}", {**e, "source": src, "seed": SEED}))
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--plan", required=True)
    ap.add_argument("--split-json", required=True)
    ap.add_argument("--assets-dir", required=True, help="dir with assets_val.jsonl and assets_test.jsonl (nightgen)")
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--n-val", type=int, default=28)
    ap.add_argument("--n-test", type=int, default=28)
    ap.add_argument("--seed", type=int, default=98)
    a = ap.parse_args(argv)
    plan = json.loads(Path(a.plan).read_text())
    sj = json.loads(Path(a.split_json).read_text())
    sel = select(plan, sj, {"val": a.n_val, "test": a.n_test}, a.seed)
    out = Path(a.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    scenes = {sid: e for sid, e in sel}
    (out / "plan.json").write_text(json.dumps({"seed": a.seed, "scenes": scenes}, indent=0))
    with open(out / "pairs.tsv", "w") as f:
        for sid, e in sel:
            f.write("\t".join(map(str, (sid, e["split"], e["layout"], e["stratum"], e["dish"], len(e["items"]), e["source"]))) + "\n")
    with open(out / "assets_all.jsonl", "w") as f:
        for sp in ("val", "test"):
            f.write(Path(a.assets_dir, f"assets_{sp}.jsonl").read_text())
    n_items = sum(len(e["items"]) for _, e in sel)
    print(f"{len(sel)} scenes, {n_items} items; by split {dict(sorted({s: sum(e['split'] == s for _, e in sel) for s in ('val', 'test')}.items()))}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
