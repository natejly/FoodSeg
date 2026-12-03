"""samprompt2 P7 / P4b: score-floor, mask-NMS and container-suppression settings applied to a dump (CPU).

    python -m eval.sp2_filter sweep  --dump DIR --list LIST --out OUT.json [--shard i --nshards n]      2D metrics of every configuration of GRID on the dump
    python -m eval.sp2_filter write  --dump DIR --list LIST --out DIR2 --cfg JSON                        write the filtered dump (replayable by the unchanged lift)

cfg keys: gmin (drop generic masks with score < gmin), nmin (same for every oracle-name prompt), nms (per-prompt mask NMS IoU, None = off),
supp (P4b: drop a generic mask whose IoU with the top plate / bowl / cup detection (score >= 0.5) is > 0.5, or that is >= 70 % inside a fork / knife / spoon / napkin /
phone detection of score >= 0.5).  Defaults reproduce the dump (gmin 0.05, nmin 0.05, nms None, supp False).  The pipeline's own thresholds (food 0.3, name 0.2) still apply
afterwards, so gmin < 0.3 / nmin < 0.2 change nothing; the grid therefore starts at the pipeline values.
Selection criterion (pre-declared, DEV 2D): clean_share - 0.5 * (false-positive masks per GT item).
"""
from __future__ import annotations

import argparse
import itertools
import json
from pathlib import Path

import numpy as np

from eval import sp2_metrics2d as M

GRID = {"gmin": [0.3, 0.4, 0.5, 0.6], "nmin": [0.2, 0.3, 0.4, 0.5], "nms": [None, 0.9, 0.7, 0.5]}
CONT = ("plate", "bowl", "cup")
CLUT = ("fork", "knife", "spoon", "napkin", "phone")


def _iou(a, b):
    u = (a | b).sum()
    return (a & b).sum() / u if u else 0.0


def nms(m, s, thr):
    order = np.argsort(-s)
    keep = []
    for i in order:
        if all(_iou(m[i], m[j]) <= thr for j in keep):
            keep.append(i)
    keep = sorted(keep, key=lambda i: -s[i])
    return m[keep], s[keep]


def suppress(m, s, dets):
    drop = np.zeros(len(s), bool)
    ref = []
    for p in CONT:
        cm, cs = dets.get(p, (None, []))
        if len(cs) and cs.max() >= 0.5:
            ref.append(("c", cm[int(np.argmax(cs))]))
    for p in CLUT:
        cm, cs = dets.get(p, (None, []))
        for k in range(len(cs)):
            if cs[k] >= 0.5:
                ref.append(("k", cm[k]))
    for i in range(len(s)):
        a = m[i].sum()
        for kind, r in ref:
            if kind == "c" and _iou(m[i], r) > 0.5:
                drop[i] = True
            if kind == "k" and a and (m[i] & r).sum() / a >= 0.7:
                drop[i] = True
    return m[~drop], s[~drop]


def topk_names(m, s, k: int, rel: float | None):
    """P8: keep the k best detections (and, with rel, only those scoring >= rel x the best)."""
    if not len(s):
        return m, s
    o = np.argsort(-s)[:max(1, int(k))]
    if rel is not None:
        o = o[s[o] >= rel * s[o[0]]]
    return m[o], s[o]


def filter_dets(dets: dict, names: list, cfg: dict, counts: dict | None = None) -> dict:
    out = dict(dets)
    gmin, nmin, thr, sup = cfg.get("gmin", 0.05), cfg.get("nmin", 0.05), cfg.get("nms"), cfg.get("supp", False)
    for p, lo in [("food", gmin)] + [(n, nmin) for n in names]:
        if p not in dets:
            continue
        m, s = dets[p]
        sel = s >= lo
        m, s = m[sel], s[sel]
        if thr is not None and len(s):
            m, s = nms(m, s, thr)
        if p == "food" and sup and len(s):
            m, s = suppress(m, s, dets)
        tk = cfg.get("topk")                       # P8: "count" = the oracle count of the name, an int = that many
        if p != "food" and tk is not None and len(s):
            m, s = topk_names(m, s, (counts or {}).get(p, 1) if tk == "count" else tk, cfg.get("rel"))
        out[p] = (m, s)
    return out


def read_list(p: Path):
    return [(ln.split("\t")[0], Path(ln.split("\t")[1].strip())) for ln in p.read_text().splitlines() if ln.strip()]


def scene_names(sd: Path):
    inst = json.loads((sd / "gt/masks/instances.json").read_text())
    gname = {int(k): M.clean_name(v["name"]) for k, v in inst.items() if int(k) < 252}
    return gname, sorted(set(gname.values()))


def scene_counts(sd: Path) -> dict:
    inst = json.loads((sd / "gt/masks/instances.json").read_text())
    c: dict = {}
    for k, v in inst.items():
        if int(k) < 252:
            n = M.clean_name(v["name"])
            c[n] = c.get(n, 0) + 1
    return c


def configs():
    ks = list(GRID)
    return [dict(zip(ks, v)) for v in itertools.product(*[GRID[k] for k in ks])]


def sweep(a):
    from foodscan.sam_replay import ReplayBackend
    cfgs = configs() + [{**c, "supp": True} for c in configs()[:1]]
    res = {json.dumps(c, sort_keys=True): {} for c in cfgs}
    for sset, sd in read_list(a.list)[a.shard::a.nshards]:
        f = a.dump / sset / f"{sd.name}.npz"
        if not f.exists():
            continue
        rb = ReplayBackend(f)
        gname, names = scene_names(sd)
        names = [n for n in names if n in set(rb.idx["prompts"])]
        files = sorted((sd / "rgb").glob("*.jpg"), key=lambda p: int(p.stem))
        acc = {k: {} for k in res}
        for fi in range(len(rb.idx["frames"])):
            hw = rb.idx["frames"][str(fi)]["hw"]
            gt = M.load_gt(sd, fi, hw, files)
            dets = {p: rb.detect(fi, p) for p in rb.idx["prompts"]}
            for c in cfgs:
                d = filter_dets(dets, names, c)
                S = M.frame_stats(*d["food"], gt, gname, {n: d[n] for n in names}, 0.3, 0.2)
                t = acc[json.dumps(c, sort_keys=True)]
                for k, v in S.items():
                    t[k] = t.get(k, 0.0) + v
        for k in res:
            res[k][sd.name] = acc[k]
        print("ok", sd.name, flush=True)
    a.out.write_text(json.dumps(res, default=float))


def write(a):
    from foodscan.sam_replay import ReplayBackend, save_dump
    cfg = json.loads(a.cfg)
    for sset, sd in read_list(a.list):
        f = a.dump / sset / f"{sd.name}.npz"
        o = a.out / sset / f"{sd.name}.npz"
        if not f.exists() or o.exists():
            continue
        rb = ReplayBackend(f)
        _, names = scene_names(sd)
        names = [n for n in names if n in set(rb.idx["prompts"])]
        cnt = scene_counts(sd)
        frames = [filter_dets({p: rb.detect(fi, p) for p in rb.idx["prompts"]}, names, cfg, cnt) for fi in range(len(rb.idx["frames"]))]
        o.parent.mkdir(parents=True, exist_ok=True)
        meta = {k: v for k, v in rb.idx.items() if k not in ("prompts", "frames")}
        tmp = o.with_name(o.name + ".tmp.npz")
        save_dump(tmp, rb.idx["prompts"], frames, {**meta, "sp2_filter": cfg, "mask_source": "sam3_sp2_filter"})
        tmp.replace(o)
        print("ok", sd.name, flush=True)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["sweep", "write"])
    ap.add_argument("--dump", type=Path, required=True)
    ap.add_argument("--list", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--cfg", default="{}")
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--nshards", type=int, default=1)
    a = ap.parse_args(argv)
    (sweep if a.cmd == "sweep" else write)(a)


if __name__ == "__main__":
    main()
