"""samprompt2: 2D mask metrics of a SAM 3 dump against the GT instance masks (CPU, numpy + PIL).

    python -m eval.sp2_metrics2d score --dump DIR --list LIST --out OUT.json [--food-thr 0.3 --name-thr 0.2]
    python -m eval.sp2_metrics2d compare --a A.json --b B.json [--boot 5000]        paired scene-clustered bootstrap, B - A

DIR/<set>/<scene>.npz = dump (foodscan.sam_replay format, frames at 1008 x 756).  LIST lines `<set>\t<scan dir>`.  GT = gt/masks/<frame>.png (1920 x 1440 ids,
nearest-resized to the dump size) + gt/masks/instances.json; ids < 252 are food items.  No GT is used except to score.

Per frame, generic masks = the dump's generic key ("food" slot) with score >= food-thr.  GT item i (area >= MIN_AREA px) and generic mask j: n_ji = |j & i|.
  participant:  n_ji / |j| >= 0.2 and n_ji / |i| >= 0.1;  mask merged = >= 2 participants;  mask false positive = < 50 % of its area on GT food.
  item: best mask = argmax IoU; missed = best IoU < 0.1; merged = item is a participant of its best mask and that mask is merged (merged_diff: another participant
  has a different name); clean = IoU >= 0.5 and not merged.  mean best IoU counts missed as 0.
Name fire, per oracle name n with its prompt's detections of score >= name-thr: area on a GT item of name n (right), on a GT food item of another name (wrong),
elsewhere (bg / dish / clutter).  wrong_share = wrong / (right + wrong); also per detection (wrong majority = wrong > right and wrong > 50 % of its area) and for the
top-scoring detection per (frame, name).
All numbers are ratios of per-scene sums; CIs resample scenes.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image

MIN_AREA = 150
PART_MASK, PART_ITEM = 0.2, 0.1


def clean_name(s: str) -> str:
    return " ".join(str(s).replace("_", " ").lower().split())


def load_gt(sd: Path, fi: int, hw, files=None):
    f = files[fi]
    g = Image.open(sd / "gt/masks" / (f.stem + ".png"))
    return np.asarray(g.resize((hw[1], hw[0]), Image.NEAREST)).astype(np.int32)


def frame_stats(masks_g: np.ndarray, scores_g: np.ndarray, gt: np.ndarray, gname: dict, name_dets: dict, food_thr: float, name_thr: float) -> dict:
    """masks_g (n,H,W) generic masks; gt (H,W) ids; gname {id: name}; name_dets {name: (masks, scores)}."""
    S = {k: 0.0 for k in ("items", "missed", "merged", "merged_diff", "clean", "iou_sum", "masks", "masks_merged", "masks_fp", "iou50",
                          "n_right", "n_wrong", "n_other", "ndet", "det_wrong", "det_right", "top1", "top1_wrong", "top1_right")}
    ids = [i for i in np.unique(gt) if 0 < i < 252 and (gt == i).sum() >= MIN_AREA]
    area_i = {i: float((gt == i).sum()) for i in ids}
    keep = [j for j in range(len(scores_g)) if scores_g[j] >= food_thr]
    cnt = {}
    areas = {}
    for j in keep:
        m = masks_g[j]
        areas[j] = float(m.sum())
        cnt[j] = np.bincount(gt[m].ravel(), minlength=256) if areas[j] else np.zeros(256, int)
    part = {}
    for j in keep:
        a = max(areas[j], 1.0)
        part[j] = [i for i in ids if cnt[j][i] / a >= PART_MASK and cnt[j][i] / area_i[i] >= PART_ITEM]
        S["masks"] += 1
        S["masks_merged"] += len(part[j]) >= 2
        food = cnt[j][1:252].sum()
        S["masks_fp"] += (food / a) < 0.5
    for i in ids:
        S["items"] += 1
        best, bj = 0.0, None
        for j in keep:
            u = areas[j] + area_i[i] - cnt[j][i]
            iou = cnt[j][i] / u if u else 0.0
            if iou > best:
                best, bj = iou, j
        S["iou_sum"] += best
        S["iou50"] += best >= 0.5
        if best < 0.1:
            S["missed"] += 1
            continue
        mer = i in part[bj] and len(part[bj]) >= 2
        S["merged"] += mer
        S["merged_diff"] += mer and any(gname[k] != gname[i] for k in part[bj] if k != i)
        S["clean"] += (best >= 0.5) and not mer
    for n, (nm, ns) in name_dets.items():
        sel = [k for k in range(len(ns)) if ns[k] >= name_thr]
        right_ids = [i for i in range(1, 252) if gname.get(i) == n]
        r_mask = np.isin(gt, right_ids)
        w_mask = (gt > 0) & (gt < 252) & ~r_mask
        top = int(np.argmax(ns)) if len(ns) and ns.max() >= name_thr else None
        for k in sel:
            m = nm[k]
            a = float(m.sum())
            if not a:
                continue
            r, w = float((m & r_mask).sum()), float((m & w_mask).sum())
            S["n_right"] += r
            S["n_wrong"] += w
            S["n_other"] += a - r - w
            S["ndet"] += 1
            S["det_wrong"] += (w > r) and (w / a > 0.5)
            S["det_right"] += (r > w) and (r / a > 0.5)
            if k == top:
                S["top1"] += 1
                S["top1_wrong"] += (w > r) and (w / a > 0.5)
                S["top1_right"] += (r > w) and (r / a > 0.5)
    return S


def scene_stats(dump: Path, sd: Path, food_thr: float, name_thr: float, generic_key: str = "food") -> dict:
    from foodscan.sam_replay import ReplayBackend
    rb = ReplayBackend(dump)
    inst = json.loads((sd / "gt/masks/instances.json").read_text())
    gname = {int(k): clean_name(v["name"]) for k, v in inst.items() if int(k) < 252}
    names = sorted(set(gname.values()))
    pset = set(rb.idx["prompts"])
    files = sorted((sd / "rgb").glob("*.jpg"), key=lambda p: int(p.stem))
    tot: dict = {}
    for fi in range(len(rb.idx["frames"])):
        hw = rb.idx["frames"][str(fi)]["hw"]
        gt = load_gt(sd, fi, hw, files)
        mg, sg = rb.detect(fi, generic_key)
        nd = {n: rb.detect(fi, n) for n in names if n in pset}
        s = frame_stats(mg, sg, gt, gname, nd, food_thr, name_thr)
        for k, v in s.items():
            tot[k] = tot.get(k, 0.0) + v
    return tot


RATIOS = {
    "merged_item_share": ("merged", "items"), "merged_diff_share": ("merged_diff", "items"), "missed_share": ("missed", "items"),
    "clean_share": ("clean", "items"), "mean_best_iou": ("iou_sum", "items"), "iou50_share": ("iou50", "items"),
    "merged_mask_share": ("masks_merged", "masks"), "fp_mask_share": ("masks_fp", "masks"),
    "masks_per_item": ("masks", "items"),
    "name_wrong_area_share": ("n_wrong", ("n_right", "n_wrong")), "name_wrong_area_of_all": ("n_wrong", ("n_right", "n_wrong", "n_other")),
    "name_right_area_of_all": ("n_right", ("n_right", "n_wrong", "n_other")),
    "det_wrong_major_share": ("det_wrong", "ndet"), "det_right_major_share": ("det_right", "ndet"),
    "top1_wrong_major_share": ("top1_wrong", "top1"), "top1_right_major_share": ("top1_right", "top1"),
}


def ratio(sc: dict, scenes: list[str], num: str, den) -> float:
    dens = (den,) if isinstance(den, str) else den
    n = sum(sc[s].get(num, 0.0) for s in scenes)
    d = sum(sc[s].get(k, 0.0) for s in scenes for k in dens)
    return n / d if d else float("nan")


def summary(sc: dict, boot: int = 2000, seed: int = 0) -> dict:
    scenes = sorted(sc)
    rng = np.random.default_rng(seed)
    draws = [list(rng.choice(scenes, len(scenes))) for _ in range(boot)]
    out = {"n_scenes": len(scenes), "n_items": sum(sc[s]["items"] for s in scenes)}
    for k, (a, b) in RATIOS.items():
        v = ratio(sc, scenes, a, b)
        bs = [ratio(sc, d, a, b) for d in draws]
        out[k] = [v, float(np.nanpercentile(bs, 2.5)), float(np.nanpercentile(bs, 97.5))]
    return out


def paired(a: dict, b: dict, boot: int = 5000, seed: int = 0) -> dict:
    scenes = sorted(set(a) & set(b))
    rng = np.random.default_rng(seed)
    draws = [list(rng.choice(scenes, len(scenes))) for _ in range(boot)]
    out = {"n_scenes": len(scenes)}
    for k, (n, d) in RATIOS.items():
        v = ratio(b, scenes, n, d) - ratio(a, scenes, n, d)
        bs = [ratio(b, x, n, d) - ratio(a, x, n, d) for x in draws]
        out[k] = [v, float(np.nanpercentile(bs, 2.5)), float(np.nanpercentile(bs, 97.5))]
    return out


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("score")
    s.add_argument("--dump", type=Path, required=True)
    s.add_argument("--list", type=Path, required=True)
    s.add_argument("--out", type=Path, required=True)
    s.add_argument("--food-thr", type=float, default=0.3)
    s.add_argument("--name-thr", type=float, default=0.2)
    s.add_argument("--boot", type=int, default=2000)
    c = sub.add_parser("compare")
    c.add_argument("--a", type=Path, required=True)
    c.add_argument("--b", type=Path, required=True)
    c.add_argument("--boot", type=int, default=5000)
    a = ap.parse_args(argv)
    if a.cmd == "score":
        sc = {}
        for ln in a.list.read_text().splitlines():
            if not ln.strip():
                continue
            sset, d = ln.split("\t")[:2]
            sd = Path(d.strip())
            f = a.dump / sset / f"{sd.name}.npz"
            if not f.exists():
                print("missing dump", sd.name, flush=True)
                continue
            sc[sd.name] = scene_stats(f, sd, a.food_thr, a.name_thr)
        res = {"dump": str(a.dump), "food_thr": a.food_thr, "name_thr": a.name_thr, "per_scene": sc, "summary": summary(sc, a.boot)}
        a.out.parent.mkdir(parents=True, exist_ok=True)
        a.out.write_text(json.dumps(res, default=float))
        for k, v in res["summary"].items():
            print(k, v if not isinstance(v, list) else f"{v[0]:.3f} [{v[1]:.3f}, {v[2]:.3f}]")
    else:
        A = json.loads(a.a.read_text())["per_scene"]
        B = json.loads(a.b.read_text())["per_scene"]
        for k, v in paired(A, B, a.boot).items():
            print(k, v if not isinstance(v, list) else f"{v[0]:+.3f} [{v[1]:+.3f}, {v[2]:+.3f}]")


if __name__ == "__main__":
    main()
