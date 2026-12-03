"""samprompt2 P6: 3D-consistent prompting.  Every instance of the baseline (P0) lift is projected into every frame; its visible points' bounding box is a positive box
exemplar of the generic text "single food item" (boxes of other projected instances that overlap it are negative exemplars), SAM 3 is run on the full 1008 x 756 frame, and
the candidate whose box overlaps the prompt box best (IoU >= 0.3) becomes that instance's mask in this frame.  The dump's generic key := these masks (a frame where the 2D
generic mask had merged two items now gets one mask per 3D instance); names / container / clutter prompts are copied from the base dump.  --no-neg = positives only (P6p).

    python -m eval.sp2_p6 --base-dump DIR --lift-root RUNS --cloud-dir DIR --list LIST --out ROOT/<arm> [--no-neg]

GT-free (the instances come from the unchanged lift of the base dump; oracle names only enter through the base dump).
"""
from __future__ import annotations

import argparse
import json
import os
import time
import traceback
from pathlib import Path

import numpy as np
from PIL import Image

from eval import sp2_dump as D

MIN_VIS_PTS = 30
PCT = (2, 98)
PAD = 3


def instance_box(mu: np.ndarray, mv: np.ndarray, hw, pct=PCT, pad: int = PAD):
    if len(mu) < MIN_VIS_PTS:
        return None
    x0, x1 = np.percentile(mu, pct)
    y0, y1 = np.percentile(mv, pct)
    return (max(0.0, x0 - pad), max(0.0, y0 - pad), min(float(hw[1]), x1 + pad), min(float(hw[0]), y1 + pad))


def box_iou(a, b) -> float:
    iw, ih = min(a[2], b[2]) - max(a[0], b[0]), min(a[3], b[3]) - max(a[1], b[1])
    if iw <= 0 or ih <= 0:
        return 0.0
    i = iw * ih
    return i / ((a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - i)


def negatives(me: int, boxes: dict, nmax: int = 3):
    out = []
    for j, b in boxes.items():
        if j == me:
            continue
        o = box_iou(boxes[me], b)
        if o > 0:
            out.append((-o, b))
    out.sort(key=lambda t: t[0])
    return [b for _, b in out[:nmax]]


def pick(masks: np.ndarray, scores: np.ndarray, prompt_box, min_iou: float = 0.3):
    best, bi = 0.0, None
    for i in range(len(scores)):
        bb = D.mask_bbox(masks[i])
        if bb is None:
            continue
        v = box_iou(prompt_box, bb)
        if v >= min_iou and v + 1e-3 * float(scores[i]) > best:
            best, bi = v + 1e-3 * float(scores[i]), i
    return bi


def run_scene(sd: Path, base_path: Path, lift_path: Path, cloud_cache: Path, out: Path, sam: D.Sam, use_neg: bool) -> dict:
    from eval.heat_field import load_cloud
    from foodscan.labels import visible_indices
    from foodscan.sam_replay import ReplayBackend, save_dump
    rb = ReplayBackend(base_path)
    prompts = rb.idx["prompts"]
    scan, pts, nrm, _, _ = load_cloud(sd, cloud_cache)
    lab = np.load(lift_path, allow_pickle=True)["lift_label"]
    assert len(lab) == len(pts), "lift cloud differs from the cached cloud"
    ids = [int(i) for i in np.unique(lab) if 0 < i < 252 and (lab == i).sum() >= 50]
    by_index = {f.index: f for f in scan.frames}
    files = sorted((sd / "rgb").glob("*.jpg"), key=lambda p: int(p.stem))
    frames, st_ = [], {"inst_frames": 0, "picked": 0, "unmatched": 0}
    for fi, f in enumerate(files):
        hw = tuple(rb.idx["frames"][str(fi)]["hw"])
        fr = by_index.get(int(f.stem))
        dets = {p: rb.detect(fi, p) for p in prompts}
        boxes = {}
        if fr is not None:
            idx, mu, mv, _ = visible_indices(fr, pts, hw, depth_tol=0.02, min_conf=1, normals=nrm)
            la = lab[idx]
            for i in ids:
                s = la == i
                b = instance_box(mu[s], mv[s], hw)
                if b is not None:
                    boxes[i] = b
        if boxes:
            img = Image.open(f).convert("RGB")
            img = img.resize((hw[1], hw[0]), Image.BILINEAR)
            st = sam.set_image(img)
            wh = (hw[1], hw[0])
            ml, sl = [], []
            for i, b in boxes.items():
                st_["inst_frames"] += 1
                m, s = sam.session(st, D.GENERIC, [b], negatives(i, boxes) if use_neg else [], wh, hw)
                k = pick(m, s, b) if len(s) else None
                if k is None:
                    st_["unmatched"] += 1
                    continue
                st_["picked"] += 1
                ml.append(m[k])
                sl.append(float(s[k]))
            sam.b.proc.reset_all_prompts(st)
            del st
            keep = D.dedupe_masks(ml, 0.85)
            ml = [m for m, k in zip(ml, keep) if k]
            sl = [s for s, k in zip(sl, keep) if k]
            if ml:
                o = np.argsort(-np.array(sl))
                dets["food"] = (np.stack([ml[i] for i in o]), np.array([sl[i] for i in o], np.float32))
            else:
                dets["food"] = (np.zeros((0, *hw), bool), np.zeros(0, np.float32))
        frames.append(dets)
    meta = {k: v for k, v in rb.idx.items() if k not in ("prompts", "frames")}
    tmp = out.with_name(out.name + ".tmp.npz")
    save_dump(tmp, prompts, frames, {**meta, "mask_source": "sam3_sp2_p6" + ("" if use_neg else "p"), "base_dump": str(base_path), "p6_stats": st_})
    os.replace(tmp, out)
    return st_


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base-dump", type=Path, required=True)
    ap.add_argument("--lift-root", type=Path, required=True)
    ap.add_argument("--cloud-dir", type=Path, required=True)
    ap.add_argument("--list", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--no-neg", action="store_true")
    ap.add_argument("--limit", type=int, default=None)
    a = ap.parse_args(argv)
    scenes = [(ln.split("\t")[0], Path(ln.split("\t")[1].strip())) for ln in a.list.read_text().splitlines() if ln.strip()][:a.limit]
    sam = None
    for sset, sd in scenes:
        o = a.out / sset / f"{sd.name}.npz"
        lift = a.lift_root / f"{sd.name}.lift.npz"
        base = a.base_dump / sset / f"{sd.name}.npz"
        if o.exists() or not lift.exists() or not base.exists():
            continue
        o.parent.mkdir(parents=True, exist_ok=True)
        try:
            if sam is None:
                sam = D.Sam()
            t = time.time()
            print("ok", sd.name, run_scene(sd, base, lift, a.cloud_dir / f"{sd.name}.npz", o, sam, not a.no_neg), f"{time.time() - t:.0f}s", flush=True)
        except Exception:                                                                     # noqa: BLE001
            print("FAIL", sd.name, flush=True)
            traceback.print_exc()


if __name__ == "__main__":
    main()
