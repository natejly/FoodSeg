"""GT-only per-item strata + touching groups for the plated ladder (no pipeline).

    python -m eval.plated_ladder_gt --list dev.txt --out gt_info.json [--shard T --nshards N]

Per scene: container kind, per item gt_ml / source / stack_frac (footprint cells under a neighbour, errbudget_synth_gt) / touch_frac / group (union-find of items whose GT
surface points come within 4 mm of each other, food labels only). One JSON {scene_key: {container, items: {id: {...}}}} per shard (merge them with plated_ladder_report).
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

from eval.errbudget_synth_gt import scene as gt_scene

CONTACT_M = 0.004


def groups(sd: Path) -> dict[int, int]:
    z = np.load(sd / "gt/points.npz")
    X, L = z["xyz"].astype(float), z["label"].astype(int)
    m = (L > 0) & (L < 252)
    X, L = X[m], L[m]
    ids = sorted(set(L.tolist()))
    par = {i: i for i in ids}

    def find(i):
        while par[i] != i:
            par[i] = par[par[i]]
            i = par[i]
        return i
    trees = {i: cKDTree(X[L == i]) for i in ids}
    for a in ids:
        for b in ids:
            if a < b and trees[a].query(X[L == b][::3], distance_upper_bound=CONTACT_M)[0].min() < CONTACT_M:
                par[find(a)] = find(b)
    return {i: find(i) for i in ids}


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--list", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--nshards", type=int, default=1)
    a = ap.parse_args(argv)
    out = {}
    for ln in [x.split("\t") for x in a.list.read_text().splitlines() if x.strip()][a.shard::a.nshards]:
        sset, sd = ln[0], Path(ln[1])
        g = json.loads((sd / "gt.json").read_text())
        s, gr = gt_scene(sd), groups(sd)
        out[f"{sset}:{sd.name}"] = {"container": g["container"]["kind"], "items": {str(i): {
            "gt_ml": v["gt_ml"], "name": v["name"], "source": v["source"], "stack_frac": v["stack_frac"], "touch_frac": v["touch_frac"],
            "group": gr.get(i, i), "hm_hid": v["hm_hid"], "under_nbr": v["under_nbr"]} for i, v in s.items()}}
        print("ok", sd.name, flush=True)
    a.out.write_text(json.dumps(out))


if __name__ == "__main__":
    main()
