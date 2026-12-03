"""CLI for the geometry refinement method 'geom' (stages in geom_stages.py).

python -m eval.segmethods.geom_refine --runs RUNS_DIR --manifest M --scenes LIST_OR_FILE --out OUT \
    --kw '{"stages":["clean","complete","count"], "split":"watershed", ...}'

Input: baseline lift output (<scene>.lift.npz + <scene>.json) in RUNS_DIR (dir containing the scene files).
Oracle names + per-name counts come from the manifest only. Writes <scene>.seg.npz/.seg.json to OUT.
"""
from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

import numpy as np

from eval.segmethods import geom_stages as G

DEFAULT_KW = {
    "stages": ["clean", "complete", "count", "boundary"],
    "clean": {}, "complete": {}, "count": {}, "boundary": {},
    "split": "watershed",
}


def refine_scene(xyz, lab, names, want, kw, up, votes=None):
    """xyz world (N,3); lab lift labels (0 none, 253 clutter, 254 container, <252 instance); names {id: name};
    want {name: count}; up: world up vector (unit). Returns (new instance label array (N,) int32, names, diag)."""
    up = np.asarray(up, float)
    inst = np.where(lab < 252, lab, 0).astype(np.int32)
    cont = lab == 254
    origin = np.median(xyz[inst > 0], 0) if (inst > 0).any() else xyz.mean(0)
    P = G.to_local(xyz, up, origin)
    # orient 'up' so labelled food sits above the bulk of points (table)
    if (inst > 0).any() and np.median(P[inst > 0, 2]) < np.percentile(P[:, 2], 30):
        up = -up
        P = G.to_local(xyz, up, origin)
    ctx = G.Ctx(P, inst, cont, names)
    for st in kw.get("stages", []):
        a = dict(kw.get(st, {}))
        if st == "clean":
            G.stage_clean(ctx, **a)
        elif st == "complete":
            G.stage_complete(ctx, **a)
        elif st == "count":
            if kw.get("count_mode", "total") == "total":
                from eval.segmethods.geom_count import stage_count_total
                stage_count_total(ctx, want, votes=votes, split=kw.get("split", "watershed"), **a)
            else:
                G.stage_count(ctx, want, split=kw.get("split", "watershed"), **a)
        elif st == "boundary":
            G.stage_boundary(ctx, **a)
        else:
            raise ValueError(st)
    return ctx.lab, ctx.names, ctx.diag


def run(args):
    kw = json.loads(args.kw) if args.kw else {}
    cfg = {**DEFAULT_KW, **kw}
    man = json.loads(Path(args.manifest).read_text())["scenes"]
    sc = args.scenes
    scenes = [l.split()[0] for l in Path(sc).read_text().splitlines() if l.strip()] if Path(sc).exists() else sc.split(",")
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    for s in scenes:
        if (out / f"{s}.seg.npz").exists() and not args.force:
            continue
        rd = Path(args.runs)
        z = np.load(rd / f"{s}.lift.npz", allow_pickle=True)
        rj = json.loads((rd / f"{s}.json").read_text())
        inst = json.loads(str(z["instances"]))
        names = {int(k): v["name"] for k, v in inst.items()}
        want = dict(Counter(G._norm(i["name"]) for i in man[s]["items"]))
        up = np.asarray(rj.get("plane_normal") or [0, 1, 0], float)
        votes = {int(k): v.get("name_px") for k, v in inst.items()}
        lab, nm, diag = refine_scene(z["xyz"].astype(np.float64), z["lift_label"], names, want, cfg, up, votes)
        keep = lab > 0
        ids = sorted(int(i) for i in np.unique(lab[keep]))
        remap = {i: k + 1 for k, i in enumerate(ids)}
        new = np.zeros(len(lab), np.int32)
        for i, k in remap.items():
            new[lab == i] = k
        np.savez_compressed(out / f"{s}.seg.npz", xyz=z["xyz"].astype(np.float32), label=new)
        (out / f"{s}.seg.json").write_text(json.dumps(
            {"instances": {str(k): {"name": nm.get(i, "?")} for i, k in remap.items()}, "diag": diag, "cfg": cfg},
            default=lambda o: o.item() if hasattr(o, "item") else str(o)))
        print(s, len(ids), "inst", diag.get("count", ""), flush=True)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", required=True)
    ap.add_argument("--manifest", required=True)
    ap.add_argument("--scenes", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--kw", default="")
    ap.add_argument("--force", action="store_true")
    run(ap.parse_args(argv))


if __name__ == "__main__":
    main()
