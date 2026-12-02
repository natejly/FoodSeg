"""Track A step 1b: direct grounding quality of vlmprompt_ground output against gt/masks (EVALUATION ONLY, never used at inference).

    python -m eval.segmethods.vlmprompt_eval --ground GROUND_DIR --list LIST --out OUT.json [--convention rel1000|abs|both] [--min-px 60]

Per frame and per name: GT instances of that name that are visible (>= min_px pixels at 1008 side) are matched to the predicted items of that name by
Hungarian assignment on box IoU. Reports box IoU, point-in-correct-instance rate, count error and duplicate-collapse rate (two predictions on one GT instance).
"""
from __future__ import annotations

import argparse
import json
from collections import defaultdict
from pathlib import Path

import numpy as np

from eval.segmethods.vlmprompt_ground import parse_items, snap_label


def gt_instances(scan: Path, fi: int, hw: tuple[int, int], min_px: int = 60) -> list[dict]:
    """Visible GT items of frame fi at resolution hw: [{id,name,box (normalised xyxy),mask}] (ids < 252)."""
    from PIL import Image
    names = {int(k): v["name"] for k, v in json.loads((scan / "gt/masks/instances.json").read_text()).items() if int(k) < 252}
    m = Image.open(scan / "gt/masks" / f"{fi:06d}.png")
    m = np.array(m.resize((hw[1], hw[0]), Image.NEAREST))
    out = []
    for i, n in names.items():
        mk = m == i
        if mk.sum() < min_px:
            continue
        ys, xs = np.where(mk)
        out.append({"id": i, "name": n, "mask": mk,
                    "box": [xs.min() / hw[1], ys.min() / hw[0], (xs.max() + 1) / hw[1], (ys.max() + 1) / hw[0]]})
    return out


def box_iou(a, b) -> float:
    iw = min(a[2], b[2]) - max(a[0], b[0])
    ih = min(a[3], b[3]) - max(a[1], b[1])
    if iw <= 0 or ih <= 0:
        return 0.0
    inter = iw * ih
    return inter / ((a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter)


def point_in(mask: np.ndarray, p) -> bool:
    h, w = mask.shape
    x, y = min(int(p[0] * w), w - 1), min(int(p[1] * h), h - 1)
    return bool(mask[y, x])


def eval_frame(items: list[dict], gts: list[dict]) -> dict:
    """items: parsed (label snapped, normalised box/point). Returns per-GT-instance rows and counts."""
    from scipy.optimize import linear_sum_assignment
    by_name = defaultdict(list)
    for g in gts:
        by_name[g["name"]].append(g)
    rows, n_pred, dup = [], 0, 0
    for name, gl in by_name.items():
        pl = [it for it in items if it["label"] == name]
        n_pred += len(pl)
        iou = np.zeros((len(gl), len(pl)))
        for a, g in enumerate(gl):
            for b, it in enumerate(pl):
                if it["box"] is not None:
                    iou[a, b] = box_iou(g["box"], it["box"])
        asg = {}
        if len(pl):
            r, c = linear_sum_assignment(-iou)
            asg = dict(zip(r, c))
        for a, g in enumerate(gl):
            b = asg.get(a)
            it = pl[b] if b is not None else None
            pt_ok = point_in(g["mask"], it["point"]) if (it is not None and it["point"] is not None) else None
            rows.append({"id": g["id"], "name": name, "n_same_name": len(gl),
                         "iou_assigned": float(iou[a, b]) if b is not None else 0.0, "point_in_own": pt_ok})
        hits = defaultdict(int)
        for it in pl:
            if it["point"] is None:
                continue
            for g in gl:
                if point_in(g["mask"], it["point"]):
                    hits[g["id"]] += 1
        dup += sum(max(v - 1, 0) for v in hits.values())
    return {"rows": rows, "n_pred": n_pred, "n_gt": len(gts), "dups": dup}


def summarise(rows: list[dict], frames: list[dict]) -> dict:
    iou = np.array([r["iou_assigned"] for r in rows]) if rows else np.zeros(1)
    pts = [r["point_in_own"] for r in rows if r["point_in_own"] is not None]
    dup_rows = [r for r in rows if r["n_same_name"] > 1]
    return {"n_gt_instances": len(rows), "mean_box_iou": float(iou.mean()), "frac_iou_ge_0.5": float((iou >= 0.5).mean()),
            "frac_iou_ge_0.75": float((iou >= 0.75).mean()), "point_in_own_instance": float(np.mean(pts)) if pts else None,
            "n_points": len(pts),
            "dup_name_mean_box_iou": float(np.mean([r["iou_assigned"] for r in dup_rows])) if dup_rows else None,
            "dup_name_n": len(dup_rows),
            "pred_per_gt": float(sum(f["n_pred"] for f in frames) / max(sum(f["n_gt"] for f in frames), 1)),
            "duplicate_hits_per_frame": float(np.mean([f["dups"] for f in frames])) if frames else None}


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ground", type=Path, required=True)
    ap.add_argument("--list", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--convention", default="both", choices=["rel1000", "abs", "both"])
    ap.add_argument("--min-px", type=int, default=60)
    a = ap.parse_args(argv)
    convs = ["rel1000", "abs"] if a.convention == "both" else [a.convention]
    scenes = [Path(ln.split("\t")[1]) for ln in a.list.read_text().splitlines() if ln.strip()]
    res = {c: {"rows": [], "frames": [], "per_scene": {}} for c in convs}
    for sd in scenes:
        f = a.ground / f"{sd.name}.ground.json"
        if not f.exists():
            continue
        g = json.loads(f.read_text())
        labels = list(g["counts"])
        for c in convs:
            rows, frames = [], []
            for stem, fr in g["frames"].items():
                hw = tuple(fr["hw"])
                items = parse_items(fr["raw"], labels, c, hw)
                for it in items:
                    it["label"] = snap_label(it["label"], labels)
                e = eval_frame(items, gt_instances(sd, int(stem), hw, a.min_px))
                rows += [{**r, "scene": sd.name, "frame": int(stem)} for r in e["rows"]]
                frames.append(e)
            res[c]["rows"] += rows
            res[c]["frames"] += frames
            res[c]["per_scene"][sd.name] = summarise(rows, frames)
    out = {c: {"overall": summarise(v["rows"], v["frames"]), "per_scene": v["per_scene"]} for c, v in res.items()}
    a.out.write_text(json.dumps(out, indent=1))
    for c, v in out.items():
        print(c, json.dumps(v["overall"]))


if __name__ == "__main__":
    main()
