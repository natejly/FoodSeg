"""Merge the recipe-v2 scene family into the overnight chain's files (docs/NIGHTGEN.md, docs/SIM_V2.md).  Pure json, no GPU.

    python -m eval.simv2_queue --v1-dir $P/nightgen --v2-dir $P/simv2/plan_v2 --out-plan PLAN_OUT --out-queue QUEUE_V2_OUT [--n-first 30] [--max-train N] [--check-only]

* checks that the v2 plan used the SAME category split as the chain (SPLIT.json meshes / categories and the assets_<split>.jsonl pools identical) and that no scene id collides;
* PLAN_OUT = the v1 plan.json with the v2 scenes added (v1 entries untouched; plan.json is read per scene by synth.batch --mesh-plan and by the manifest);
* QUEUE_V2_OUT = the v2 queue, one json line per scene with "recipe": "v2": the first 2 x n_first scenes are v2 val and held-out alternately (n_first each), then blocks of 10
  (8 train, 1 val, 1 test), like the v1 queue; --max-train truncates the train scenes.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from eval.nightgen_plan import queue_order


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--v1-dir", required=True)
    ap.add_argument("--v2-dir", required=True)
    ap.add_argument("--out-plan")
    ap.add_argument("--out-queue")
    ap.add_argument("--n-first", type=int, default=30)
    ap.add_argument("--max-train", type=int, default=None)
    ap.add_argument("--check-only", action="store_true")
    a = ap.parse_args()
    d1, d2 = Path(a.v1_dir), Path(a.v2_dir)
    s1, s2 = json.load(open(d1 / "SPLIT.json")), json.load(open(d2 / "SPLIT.json"))
    assert s1["categories"] == s2["categories"], "category split differs"
    assert [(m["id"], m["split"], m["status"]) for m in s1["meshes"]] == [(m["id"], m["split"], m["status"]) for m in s2["meshes"]], "mesh split differs"
    for k in ("train", "val", "test"):
        assert (d1 / f"assets_{k}.jsonl").read_text() == (d2 / f"assets_{k}.jsonl").read_text(), f"assets_{k}.jsonl differs"
    p1, p2 = json.load(open(d1 / "plan.json")), json.load(open(d2 / "plan.json"))
    assert not set(p1["scenes"]) & set(p2["scenes"]), "scene id collision"
    for sid in p2["scenes"]:
        assert sid[1:3] in ("95", "96", "97"), sid
    print(f"split identical; v1 plan {len(p1['scenes'])} scenes, v2 plan {len(p2['scenes'])} scenes")
    orders = {k: sorted(s for s, v in p2["scenes"].items() if v["split"] == k) for k in ("train", "val", "test")}
    if a.max_train is not None:
        orders["train"] = orders["train"][:a.max_train]
    q = queue_order(orders, n_first=a.n_first)
    print("v2 queue", len(q), {k: len(v) for k, v in orders.items()}, "first 8:", q[:8])
    if a.check_only:
        return
    merged = dict(p1)
    merged["scenes"] = {**p1["scenes"], **{k: dict(v, recipe="v2") for k, v in p2["scenes"].items()}}
    Path(a.out_plan).write_text(json.dumps(merged, indent=0))
    with open(a.out_queue, "w") as f:
        for n, sid in enumerate(q):
            s = p2["scenes"][sid]
            f.write(json.dumps({"n": n, "sid": sid, "split": s["split"], "stratum": s["stratum"], "dish": s["dish"], "layout": s["layout"], "seed": s["seed"],
                                "n_items": len(s["items"]), "recipe": "v2"}) + "\n")
    print("wrote", a.out_plan, a.out_queue)


if __name__ == "__main__":
    main()
