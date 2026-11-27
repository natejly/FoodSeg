"""Where does a lost GT item fail: 2D (no mask / one mask over several items) or the 3D linker / lift?  CPU, from the SAM dump.

    python -m eval.samlift_rawcheck --dump DUMP --runs RUNS --variant default --list LIST --out CSV [--sets a,b]

Per scene the per-frame instance maps segment_scan produces from the cached detections (before linking) are scored against the GT 2D instance masks
(scene gt/masks, ids < 252 = food).  Per scored GT item (>= 300 px visible in a frame) over the frames that see it:
  cov   = share of those frames in which one raw instance holds >= 60 % of the item's pixels
  pure  = share of those frames in which that instance is >= 80 % this item (otherwise it spans another item)
  clean = share of frames with both.
Joined with the item's 3D status from RUNS/<variant>/<set>/<scene>.json (gt_match): matched alone / merged / dropped / no lifted points, and the
2D class: no_mask (cov < 0.2), merged_2d (cov >= 0.2, clean < 0.3, pure < 0.5), partial (else with clean < 0.5), clean_2d (clean >= 0.5).
A 3D failure with clean_2d = linker / lift failure.  Reserved held-out sets are refused (eval.samlift_report.check_sets).
"""
from __future__ import annotations

import argparse
import csv
import json
import tempfile
from collections import Counter
from pathlib import Path

import numpy as np
from PIL import Image

from eval.samlift_report import check_sets, gt_rows

MIN_PX = 300


def item_2d(raw: dict[int, np.ndarray], gt: dict[int, np.ndarray]) -> dict[int, dict]:
    """{gt id: {frames, cov, pure, clean}} from per-frame raw instance maps (>= 1000 = instance) and GT id maps (same shape)."""
    acc: dict[int, list] = {}
    for fi, g in gt.items():
        r = raw.get(fi)
        if r is None:
            continue
        for gid in np.unique(g):
            if gid == 0 or gid >= 252:
                continue
            m = g == gid
            n = int(m.sum())
            if n < MIN_PX:
                continue
            ids, c = np.unique(r[m & (r >= 1000)], return_counts=True)
            if not len(ids):
                acc.setdefault(int(gid), []).append((False, False))
                continue
            rid = ids[c.argmax()]
            inside = int(c.max())
            cov = inside / n >= 0.6
            tot = int(((r == rid) & (g > 0) & (g < 252)).sum())
            pure = inside / max(tot, 1) >= 0.8
            acc.setdefault(int(gid), []).append((cov, pure))
    out = {}
    for gid, v in acc.items():
        a = np.array(v, float)
        out[gid] = {"frames": len(v), "cov": a[:, 0].mean(), "pure": a[:, 1].mean(), "clean": (a[:, 0] * a[:, 1]).mean()}
    return out


def class_2d(d: dict) -> str:
    if d["cov"] < 0.2:
        return "no_mask"
    if d["clean"] >= 0.5:
        return "clean_2d"
    return "merged_2d" if d["pure"] < 0.5 else "partial"


def scene_raw(sd: Path, dump: Path, names: list[str]) -> dict[int, np.ndarray]:
    from foodscan.sam_replay import ReplayBackend
    from foodscan.segment import segment_scan
    from eval.errbudget_synth_runmeal import setup
    cap: dict = {}

    def linker(raw, npx, fs):
        cap.update(raw)
        return {fi: np.zeros_like(m, np.uint8) for fi, m in raw.items()}, {}, fs, {}
    with tempfile.TemporaryDirectory() as t:
        cl = Path(t) / "scan"
        setup(sd, cl)
        segment_scan(cl, names, mode="image", out_dir=cl / "m", predictor=ReplayBackend(dump), linker=linker)
    return dict(cap)


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dump", type=Path, required=True)
    ap.add_argument("--runs", type=Path, required=True)
    ap.add_argument("--variant", default="default")
    ap.add_argument("--list", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--sets", default=None)
    ap.add_argument("--look", action="store_true")
    a = ap.parse_args(argv)
    lines = [ln.split("\t") for ln in a.list.read_text().splitlines() if ln.strip()]
    if a.sets:
        lines = [x for x in lines if x[0] in a.sets.split(",")]
    check_sets({x[0] for x in lines}, a.look)
    rows = []
    for sset, d in lines:
        sd = Path(d)
        jf = a.runs / a.variant / sset / f"{sd.name}.json"
        dump = a.dump / sset / f"{sd.name}.npz"
        if not jf.exists() or not dump.exists():
            continue
        j = json.loads(jf.read_text())
        if "error" in j or not j.get("gt_match"):
            continue
        inst = json.loads((sd / "gt/masks/instances.json").read_text())
        names = sorted({v["name"] for k, v in inst.items() if int(k) < 252})
        raw = scene_raw(sd, dump, names)
        gt = {}
        for fi, p in enumerate(sorted((sd / "gt/masks").glob("*.png"))):
            if fi in raw:
                gt[fi] = np.asarray(Image.open(p).resize(raw[fi].shape[::-1], Image.NEAREST))
        st = item_2d(raw, gt)
        stat = {r["gid"]: r["status"] for r in gt_rows(j, f"{sset}:{sd.name}")}      # matched alone / merged / dropped / no lifted points
        for g in j["gt_match"]["gt_items"]:
            if not g.get("scored"):
                continue
            d2 = st.get(g["id"])
            rows.append({"set": sset, "scene": sd.name, "gid": g["id"], "name": g["name"], "source": g["source"], "vol_ml": round(g["volume_ml"], 2),
                         "status": stat.get(g["id"], g["status"]), "frames": d2["frames"] if d2 else 0, "cov": round(d2["cov"], 3) if d2 else "", "pure": round(d2["pure"], 3) if d2 else "",
                         "clean": round(d2["clean"], 3) if d2 else "", "class2d": class_2d(d2) if d2 else "never_visible"})
        print(sset, sd.name, len(rows), flush=True)
    with open(a.out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    c = Counter((r["status"], r["class2d"]) for r in rows)
    print("\nstatus x 2D class")
    for k, v in sorted(c.items()):
        print(k, v)


if __name__ == "__main__":
    main()
