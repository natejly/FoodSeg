"""Per-frame 2D score of a SAM prompting variant against GT instance masks (CPU, from a SAM dump; no 3D).

    python -m eval.samprompt_score --dump DUMP --list LIST --out JSON [--kw key=value ...] [--names oracle|none] [--limit N] [--sets a,b]

The variant = (dump, segment_scan kwargs).  Per scene the per-frame raw instance maps segment_scan builds from the cached detections (before 3D linking,
the same maps eval.samlift_rawcheck scores) are compared with the GT 2D instance masks (scene gt/masks, ids < 252 = food).  For every (frame, GT item)
with >= 300 visible px:
  own    one raw instance holds >= 60 % of the item and >= 80 % of that instance's GT-food pixels belong to the item
  multi  covered (>= 60 %) by one raw instance that also spans another GT item (< 80 % pure)
  missed no raw instance holds >= 60 % of the item
  iou    IoU(dominant raw instance, GT item), 0 when no instance touches the item
  split  >= 2 raw instances each hold >= 25 % of the item (fragmentation; guards against "win" by shredding)
Item level (eval.samlift_rawcheck.item_2d/class_2d over the frames that see the item): clean_2d / merged_2d / partial / no_mask.
Reserved held-out sets are refused (eval.samlift_report.check_sets).  `compare` gives a scene-clustered paired bootstrap on the own share.
"""
from __future__ import annotations

import argparse
import json
import tempfile
from collections import Counter
from pathlib import Path

import numpy as np
from PIL import Image

from eval.samlift_rawcheck import MIN_PX, class_2d, item_2d
from eval.samlift_report import check_sets

FOOD_MAX = 252


def raw_maps(sd: Path, dump: Path, names: list[str], **kw) -> dict[int, np.ndarray]:
    """Per-frame raw instance maps (uint16, >= 1000 = instance) segment_scan builds from the dump; kw = segment_scan kwargs."""
    from foodscan.sam_replay import ReplayBackend
    from foodscan.segment import segment_scan
    cap: dict = {}

    def linker(raw, npx, fs):
        cap.update(raw)
        return {fi: np.zeros_like(m, np.uint8) for fi, m in raw.items()}, {}, fs, {}
    with tempfile.TemporaryDirectory() as t:
        segment_scan(sd, names, mode="image", out_dir=Path(t) / "m", predictor=ReplayBackend(dump), linker=linker, **kw)
    return dict(cap)


def gt_maps(sd: Path, shapes: dict[int, tuple]) -> dict[int, np.ndarray]:
    return {fi: np.asarray(Image.open(p).resize(shapes[fi][::-1], Image.NEAREST))
            for fi, p in enumerate(sorted((sd / "gt/masks").glob("*.png"))) if fi in shapes}


def frame_rows(raw: dict[int, np.ndarray], gt: dict[int, np.ndarray]) -> list[dict]:
    """One row per (frame, GT item with >= MIN_PX): gid, status own|multi|missed, iou, split."""
    rows = []
    for fi, g in gt.items():
        r = raw.get(fi)
        if r is None:
            continue
        food = (g > 0) & (g < FOOD_MAX)
        for gid in np.unique(g[food]):
            m = g == gid
            n = int(m.sum())
            if n < MIN_PX:
                continue
            ids, c = np.unique(r[m & (r >= 1000)], return_counts=True)
            if not len(ids):
                rows.append(dict(fi=fi, gid=int(gid), status="missed", iou=0.0, split=False))
                continue
            rid, inside = ids[c.argmax()], int(c.max())
            area = int((r == rid).sum())
            iou = inside / (n + area - inside)
            tot = int(((r == rid) & food).sum())
            if inside / n < 0.6:
                st = "missed"
            else:
                st = "own" if inside / max(tot, 1) >= 0.8 else "multi"
            rows.append(dict(fi=fi, gid=int(gid), status=st, iou=float(iou), split=bool((c >= 0.25 * n).sum() >= 2)))
    return rows


def score_scene(sd: Path, dump: Path, **kw) -> dict:
    inst = json.loads((sd / "gt/masks/instances.json").read_text())
    names = sorted({v["name"] for k, v in inst.items() if int(k) < FOOD_MAX})
    kw = dict(kw)
    if kw.pop("names", "oracle") == "none":
        names = []
    raw = raw_maps(sd, dump, names, **kw)
    gt = gt_maps(sd, {fi: m.shape for fi, m in raw.items()})
    rows = frame_rows(raw, gt)
    items = {gid: class_2d(d) for gid, d in item_2d(raw, gt).items()}
    return dict(frames=Counter(r["status"] for r in rows), iou=sum(r["iou"] for r in rows), n=len(rows),
                split=sum(r["split"] for r in rows), items=dict(Counter(items.values())))


def summarize(per_scene: dict[str, dict]) -> dict:
    s = Counter()
    for d in per_scene.values():
        s.update({k: v for k, v in d["frames"].items()})
        s["n"] += d["n"]
        s["iou"] += d["iou"]
        s["split"] += d["split"]
        s.update({"item_" + k: v for k, v in d["items"].items()})
    n = max(s["n"], 1)
    ni = max(sum(v for k, v in s.items() if k.startswith("item_")), 1)
    return {"scenes": len(per_scene), "pairs": s["n"], "own": s["own"] / n, "multi": s["multi"] / n, "missed": s["missed"] / n,
            "iou": s["iou"] / n, "split": s["split"] / n, "items": ni,
            **{k: s["item_" + k] / ni for k in ("clean_2d", "merged_2d", "partial", "no_mask")}}


def compare(a: dict[str, dict], b: dict[str, dict], key: str = "own", n_boot: int = 2000, seed: int = 0) -> tuple[float, float, float]:
    """b - a on the pooled share of `key` frames, scene-clustered paired bootstrap -> (diff, lo, hi) (95 %)."""
    ks = sorted(set(a) & set(b))
    x = np.array([[a[k]["frames"].get(key, 0), a[k]["n"], b[k]["frames"].get(key, 0), b[k]["n"]] for k in ks], float)
    f = lambda v: v[:, 2].sum() / max(v[:, 3].sum(), 1) - v[:, 0].sum() / max(v[:, 1].sum(), 1)   # noqa: E731
    rng = np.random.default_rng(seed)
    bs = [f(x[rng.integers(0, len(ks), len(ks))]) for _ in range(n_boot)]
    return float(f(x)), float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))


def _val(v: str):
    try:
        return json.loads(v)
    except ValueError:
        return v


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dump", type=Path, required=True)
    ap.add_argument("--list", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--kw", nargs="*", default=[], help="segment_scan kwargs: key=value tokens (food_thresh=0.2 names=none aux=off ...) or one JSON object")
    ap.add_argument("--sets", default=None)
    ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--look", action="store_true")
    a = ap.parse_args(argv)
    lines = [ln.split("\t") for ln in a.list.read_text().splitlines() if ln.strip()]
    if a.sets:
        lines = [x for x in lines if x[0] in a.sets.split(",")]
    check_sets({x[0] for x in lines}, a.look)
    kw = json.loads(a.kw[0]) if a.kw and a.kw[0].startswith("{") else {k: _val(v) for k, v in (t.split("=", 1) for t in a.kw)}
    if kw.get("aux") == "off":
        kw.pop("aux")
        kw.update(container_prompts=(), clutter_prompts=())
    per = {}
    for sset, d in lines[:a.limit]:
        dump = a.dump / sset / f"{Path(d).name}.npz"
        if dump.exists():
            per[f"{sset}:{Path(d).name}"] = {k: (dict(v) if isinstance(v, Counter) else v) for k, v in score_scene(Path(d), dump, **kw).items()}
    a.out.write_text(json.dumps({"kw": kw, "dump": str(a.dump), "summary": summarize(per), "scenes": per}))
    print(json.dumps(summarize(per)))


if __name__ == "__main__":
    main()
