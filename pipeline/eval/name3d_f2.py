"""F2: confusion structure across the arms (docs/NAME_3D.md section 4): which true names are missed by every arm, which are fixed by views, size, retrieval or open naming.  CPU.

    python -m eval.name3d_f2 --score score_dev.json --out OUT --model q8 [--src gt]

Per GT item (price outcome of every named arm of the model, the retrieval top-1 arms, G arms if present): B0 right / wrong, and for B0-wrong items whether a view arm (A family), a size-text arm
(T1), a retrieval-based arm (C2 / R top-1) or an open-name arm right-answers it; "all wrong" = no deployable arm gets it (F3 arms are excluded: the true name is handed to them).  F3 columns
tell whether the item is still missed when the true name is on the list (chooser / recognisability limit) or only without it (shortlist limit).
"""
from __future__ import annotations

import argparse
import json
from collections import defaultdict
from pathlib import Path

import numpy as np


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--score", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--model", default="q8")
    ap.add_argument("--src", default="gt")
    ap.add_argument("--field", default="price", choices=["price", "exact"])
    a = ap.parse_args(argv)
    S = json.loads(a.score.read_text())
    col = {"exact": 4, "row": 5, "price": 6}[a.field]
    R = S["records"][a.src]
    arms = R[a.model]
    ret = R.get("retrieval", {})
    items = [(r[0], r[1], r[2]) for r in arms["c4.T0.Cj"]]
    out = np.zeros
    def vec(rr): return np.array([r[col] for r in rr], bool)
    groups = {
        "views": [x for x in arms if x.split(".")[0] in ("n3", "n5") and x.split(".")[1] == "T0" and x.split(".")[2] in ("Cj", "Cmaj", "Carea")],
        "size": [x for x in arms if x.endswith((".T1.Cj",)) and x.split(".")[0] in ("c4", "n3", "n5")],
        "retrieval": [x for x in arms if x.startswith("C2.")] + [k for k in ret if k.startswith("R.siglip2_so400m.n5.V1.top1")],
        "open": [x for x in arms if x.split(".")[-1] in ("Oj", "Osc") and x.split(".")[0] in ("c4", "n3", "n5")],
        "scene": [x for x in arms if x.startswith("S")],
        "G": [x for x in arms if x.startswith("G1.")],
    }
    f3 = [x for x in arms if x.startswith("F3.")]
    deploy = sorted({x for k, v in groups.items() for x in v})
    pool = {**{x: vec(arms[x]) for x in arms}, **{k: vec(v) for k, v in ret.items() if k.startswith("R.siglip2_so400m.n5.V1.top1")}}
    b0 = pool["c4.T0.Cj"]
    anyd = np.any([pool[x] for x in deploy if x in pool], axis=0)
    gany = {k: (np.any([pool[x] for x in v if x in pool], axis=0) if v else np.zeros(len(items), bool)) for k, v in groups.items()}
    f3any = np.any([pool[x] for x in f3], axis=0) if f3 else np.zeros(len(items), bool)
    f3all = np.all([pool[x] for x in f3], axis=0) if f3 else np.zeros(len(items), bool)
    by = defaultdict(list)
    for i, (s, g, t) in enumerate(items):
        by[t].append(i)
    rows = []
    for t, ix in sorted(by.items(), key=lambda kv: -len(kv[1])):
        ix = np.array(ix)
        wrong = ~b0[ix]
        rows.append({"true": t, "n": len(ix), "B0_right": int(b0[ix].sum()), "any_arm_right": int(anyd[ix].sum()),
                     "fixed_by_views": int((wrong & gany["views"][ix]).sum()), "fixed_by_size": int((wrong & gany["size"][ix]).sum()),
                     "fixed_by_retrieval": int((wrong & gany["retrieval"][ix]).sum()), "fixed_by_open": int((wrong & gany["open"][ix]).sum()),
                     "fixed_by_G": int((wrong & gany["G"][ix]).sum()), "fixed_by_scene": int((wrong & gany["scene"][ix]).sum()),
                     "missed_by_every_arm": int((~anyd[ix]).sum()), "F3_all_right": int(f3all[ix].sum()), "F3_any_right": int(f3any[ix].sum()), "F3_none_right": int((~f3any[ix]).sum())})
    n = len(items)
    tot = {"n": n, "B0_right": int(b0.sum()), "any_arm_right": int(anyd.sum()), "missed_by_every_arm": int((~anyd).sum()),
           "B0_wrong_fixed_by_some_arm": int((~b0 & anyd).sum()), "F3_none_right": int((~f3any).sum()) if f3 else None, "arms_pooled": len(deploy)}
    for k in gany:
        tot[f"B0_wrong_fixed_by_{k}"] = int((~b0 & gany[k]).sum())
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / f"f2_{a.model}_{a.src}_{a.field}.json").write_text(json.dumps({"total": tot, "per_truth": rows, "groups": groups}, indent=1))
    L = [f"F2 ({a.model}, {a.src}, outcome {a.field}; {len(deploy)} deployable arms pooled; F3 = true name on the list)", "", f"totals: {json.dumps(tot)}", "",
         "| true name | n | B0 right | any arm right | missed by every arm | fixed by views | by size | by retrieval | by open | by G | by scene | F3 none right | F3 all right |", "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        L.append(f"| {r['true']} | {r['n']} | {r['B0_right']} | {r['any_arm_right']} | {r['missed_by_every_arm']} | {r['fixed_by_views']} | {r['fixed_by_size']} | {r['fixed_by_retrieval']} | {r['fixed_by_open']} | {r['fixed_by_G']} | {r['fixed_by_scene']} | {r['F3_none_right']} | {r['F3_all_right']} |")
    (a.out / f"f2_{a.model}_{a.src}_{a.field}.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
