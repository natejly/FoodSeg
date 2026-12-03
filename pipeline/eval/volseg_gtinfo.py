"""GT-only strata for the volume ladder (never an input to the pipeline): per scene container kind, per item name / volume / touch fraction / contact component / hidden-surface share.

    python -m eval.volseg_gtinfo --list LIST --out gtinfo.json

touch_frac = share of the item's surface points within 3 mm of another item (synth_learn.rm_match.gt_touch); touching = touch_frac >= TOUCH_MIN (0.05).
comp = union-find component of items whose GT surface points come within 4 mm (the pair-level oracle works inside a component).
hidden_frac = hidden_<id> points of gt/underside.npz over all GT surface points of the item (None when absent).
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

from synth_learn.rm_match import gt_items, gt_touch

CONTACT_M = 0.004
TOUCH_MIN = 0.05


def components(sd: Path, ids) -> dict[int, int]:
    z = np.load(sd / "gt/points.npz")
    X, L = z["xyz"].astype(float), z["label"].astype(int)
    m = (L > 0) & (L < 252)
    X, L = X[m], L[m]
    ids = [i for i in ids if (L == i).any()]
    par = {i: i for i in ids}

    def find(i):
        while par[i] != i:
            par[i] = par[par[i]]
            i = par[i]
        return i
    trees = {i: cKDTree(X[L == i]) for i in ids}
    for a in ids:
        for b in ids:
            if a < b and find(a) != find(b) and trees[a].query(X[L == b][::3], distance_upper_bound=CONTACT_M)[0].min() < CONTACT_M:
                par[find(b)] = find(a)
    return {i: find(i) for i in ids}


def scene_info(sd: Path) -> dict:
    g = json.loads((sd / "gt.json").read_text())
    G = gt_items(g)
    ids = [x["id"] for x in G]
    tf = gt_touch(sd / "gt/points.npz", ids)
    comp = components(sd, ids)
    z = np.load(sd / "gt/points.npz")
    L = z["label"].astype(int)
    try:
        u = np.load(sd / "gt/underside.npz")
        hid = {i: (len(u[f"hidden_{i}"]) if f"hidden_{i}" in u.files else None) for i in ids}
    except Exception:                                                                      # noqa: BLE001
        hid = {i: None for i in ids}
    items = {}
    for x in G:
        i = x["id"]
        n = int((L == i).sum())
        items[str(i)] = {"name": x["name"], "vol": x["volume_ml"], "scored": x["scored"], "touch_frac": tf.get(i, 0.0), "touching": tf.get(i, 0.0) >= TOUCH_MIN,
                         "comp": comp.get(i, i), "hidden_frac": (hid[i] / max(n, 1)) if hid.get(i) is not None else None, "n_pts": n}
    return {"container": g["container"]["kind"], "items": items}


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--list", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args(argv)
    out = {}
    for ln in [x.split("\t") for x in a.list.read_text().splitlines() if x.strip()]:
        sd = Path(ln[1])
        out[f"{ln[0]}:{sd.name}"] = scene_info(sd)
        print("ok", sd.name, flush=True)
    a.out.write_text(json.dumps(out))


if __name__ == "__main__":
    main()
