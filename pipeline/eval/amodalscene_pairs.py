"""Contact geometry of every pair of touching GT items: faces between the GT voxels of i and j, vertical (one above the other) vs lateral (side by side),
and the plan-view overlap (columns holding both items), so partition errors can be split into 'pile' (vertical overlap) vs 'side by side' contact.

    python -u eval/amodalscene_pairs.py --ds v3val|v3test|v4 --out DIR [--shard K --nshards N]
"""
from __future__ import annotations

import argparse
import json
import sys
import traceback
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:] = [str(HERE.parent)] + [p for p in sys.path if p not in ("", str(HERE))]
import numpy as np  # noqa: E402


def one(ds, scene):
    from amodal_scene import ablate as AB
    from amodal_scene import shapes as SH
    from amodal_scene.scene import Scene
    sc = Scene(ds, scene)
    cl = {}
    for it in sc.items:
        try:
            mesh, mi = SH.gt_mesh(sc, int(it["id"]), it.get("gt_ml"))
        except Exception:                                                    # noqa: BLE001
            continue
        if mesh is not None:
            cl[int(it["id"])] = SH.claim_from(SH.make_sdf(mesh, bool(mi.get("watertight"))), mesh)
    og = AB.gt_grid_owner(sc, cl)
    pairs = {}
    for ax in range(3):
        a = np.moveaxis(og, ax, 0)
        x, y = a[:-1], a[1:]
        m = (x > 0) & (y > 0) & (x != y)
        for p, q in zip(x[m], y[m]):
            k = f"{min(p, q)}-{max(p, q)}"
            d = pairs.setdefault(k, {"vert": 0, "lat": 0})
            d["vert" if ax == 2 else "lat"] += 1
    col = {}
    for i in cl:
        col[i] = (og == i).any(2)
    for k, d in pairs.items():
        i, j = map(int, k.split("-"))
        both = (col[i] & col[j]).sum()
        d["cols_both"] = int(both)
        d["cols_i"], d["cols_j"] = int(col[i].sum()), int(col[j].sum())
    return dict(scene=scene, pairs=pairs)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ds", required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--nshards", type=int, default=1)
    a = ap.parse_args()
    from amodal_scene.scene import scenes_of
    a.out.mkdir(parents=True, exist_ok=True)
    for k, s in enumerate(scenes_of(a.ds)):
        f = a.out / f"{s}.json"
        if k % a.nshards != a.shard or f.exists():
            continue
        try:
            f.write_text(json.dumps(one(a.ds, s)))
            print("done", s, flush=True)
        except Exception:                                                    # noqa: BLE001
            print("FAIL", s, traceback.format_exc()[-800:], flush=True)


if __name__ == "__main__":
    main()
