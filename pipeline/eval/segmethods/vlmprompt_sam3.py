"""Track A step 2: box-prompted SAM 3 (image mode) -> a SAM-dump (eval.samlift_dump format) that the unchanged baseline lift replays.

    python -m eval.segmethods.vlmprompt_sam3 --mode vlm|oracle --base-dump DIR --list LIST --out DUMPDIR [--ground GROUND_DIR] [--convention rel1000] [--text 1]

Takes the baseline dump (DIR/segbench/<scene>.npz) and, for every ORACLE item name, replaces that prompt's detections in each frame by one SAM 3 mask per grounded box:
the box (plus the item name as text when --text 1) is given as a positive geometric prompt, and the candidate whose box overlaps the prompt box best is kept.
The generic key "food" := all of them, so the baseline's name/instance linker runs unchanged on better 2D instances. All other prompts (plate, bowl, ...) are copied.
--mode vlm   : boxes from vlmprompt_ground (Qwen3-VL; oracle names/counts only)  -> a real method.
--mode oracle: boxes from the GT instance masks (gt/masks)                         -> ORACLE UPPER BOUND, not a method (writes mask_source sam3_box_oracle).
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

import numpy as np


def xyxy_to_cxcywh(b):
    return [(b[0] + b[2]) / 2, (b[1] + b[3]) / 2, b[2] - b[0], b[3] - b[1]]


def pick_candidate(boxes_px: np.ndarray, scores: np.ndarray, prompt_xyxy, hw, min_iou: float = 0.3):
    """Index of the SAM candidate whose box best overlaps the prompt box (normalised xyxy); None when no candidate reaches min_iou."""
    from eval.segmethods.vlmprompt_eval import box_iou
    best, bi = 0.0, None
    for i in range(len(scores)):
        b = [boxes_px[i][0] / hw[1], boxes_px[i][1] / hw[0], boxes_px[i][2] / hw[1], boxes_px[i][3] / hw[0]]
        iou = box_iou(prompt_xyxy, b)
        if iou >= min_iou and iou + 1e-3 * float(scores[i]) > best:
            best, bi = iou + 1e-3 * float(scores[i]), i
    return bi


def dedupe(masks: list[np.ndarray], thr: float = 0.85) -> list[bool]:
    keep = []
    for i, m in enumerate(masks):
        ok = True
        for j in range(i):
            if keep[j]:
                u = (m | masks[j]).sum()
                if u and (m & masks[j]).sum() / u > thr:
                    ok = False
                    break
        keep.append(ok)
    return keep


def boxes_for_frame(mode: str, scan: Path, fi: int, hw, ground: dict | None, labels: list[str], convention: str):
    """[(name, xyxy normalised)] for one frame."""
    if mode == "oracle":
        from eval.segmethods.vlmprompt_eval import gt_instances
        return [(g["name"], g["box"]) for g in gt_instances(scan, fi, hw)]
    from eval.segmethods.vlmprompt_ground import parse_items, snap_label
    fr = ground["frames"][str(fi)]
    out = []
    for it in parse_items(fr["raw"], labels, convention, tuple(fr["hw"])):
        lab = snap_label(it["label"], labels)
        if it["box"] is not None and lab in labels:
            out.append((lab, it["box"]))
    return out


def _oracle_names(sd: Path) -> list[str]:
    inst = json.loads((sd / "gt/masks/instances.json").read_text())
    return sorted({v["name"] for k, v in inst.items() if int(k) < 252})


def run_scene(sd: Path, base: Path, out: Path, backend, mode: str, ground: dict | None, convention: str, use_text: bool) -> dict:
    import torch

    from eval.segmethods.vlmprompt_ground import load_frame_image
    from foodscan.sam_replay import ReplayBackend, save_dump
    rb = ReplayBackend(base)
    prompts = rb.idx["prompts"]
    names = list(ground["counts"]) if ground else _oracle_names(sd)
    labels = [p for p in prompts if p in names]
    files = sorted((sd / "rgb").glob("*.jpg"), key=lambda p: int(p.stem))
    frames, stats = [], {"boxes": 0, "unmatched": 0}
    for fi, f in enumerate(files):
        img = load_frame_image(f)
        hw = (img.height, img.width)
        st0 = rb.set_image(img)
        dets = {p: rb.detect(st0, p) for p in prompts}
        st = backend.set_image(img)
        per_name = {n: ([], []) for n in labels}
        for name, box in boxes_for_frame(mode, sd, fi, hw, ground, labels, convention):
            stats["boxes"] += 1
            backend.proc.reset_all_prompts(st)
            with torch.no_grad(), torch.autocast("cuda", dtype=torch.float16):     # as Sam3ImageBackend.detect
                if use_text:
                    backend.proc.set_text_prompt(name, st)
                o = backend.proc.add_geometric_prompt(xyxy_to_cxcywh(box), True, st)
            sc = o["scores"].float().cpu().numpy()
            i = pick_candidate(o["boxes"].float().cpu().numpy(), sc, box, hw) if len(sc) else None
            if i is None:
                stats["unmatched"] += 1
                continue
            ms = o["masks"].reshape(-1, *o["masks"].shape[-2:]).bool().cpu().numpy()
            per_name[name][0].append(ms[i])
            per_name[name][1].append(float(sc[i]))
        allm, alls = [], []
        for n, (ml, sl) in per_name.items():
            keep = dedupe(ml)
            ml = [m for m, k in zip(ml, keep) if k]
            sl = [s for s, k in zip(sl, keep) if k]
            dets[n] = (np.array(ml, bool).reshape(-1, *hw), np.array(sl, np.float32))
            allm += ml
            alls += sl
        dets["food"] = (np.array(allm, bool).reshape(-1, *hw), np.array(alls, np.float32))
        frames.append(dets)
        backend.proc.reset_all_prompts(st)
        del st
    meta = {k: v for k, v in rb.idx.items() if k not in ("prompts", "frames")}
    meta.update(mask_source="sam3_box_oracle" if mode == "oracle" else "sam3_box_vlm", box_text=use_text, box_convention=convention, base_dump=str(base))
    tmp = out.with_name(out.name + ".tmp.npz")
    save_dump(tmp, prompts, frames, meta)
    os.replace(tmp, out)
    return stats


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", required=True, choices=["vlm", "oracle"])
    ap.add_argument("--base-dump", type=Path, required=True)
    ap.add_argument("--list", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--ground", type=Path, default=None)
    ap.add_argument("--convention", default="rel1000")
    ap.add_argument("--text", type=int, default=1)
    ap.add_argument("--min-thresh", type=float, default=0.05)
    a = ap.parse_args(argv)
    if a.mode == "vlm" and a.ground is None:
        raise SystemExit("--ground required for --mode vlm")
    from foodscan import segment
    backend = segment.Sam3ImageBackend(min_thresh=a.min_thresh, cap=60)
    for ln in a.list.read_text().splitlines():
        if not ln.strip():
            continue
        sset, d = ln.split("\t")[:2]
        sd = Path(d)
        f = a.out / sset / f"{sd.name}.npz"
        base = a.base_dump / sset / f"{sd.name}.npz"
        if f.exists() or not base.exists():
            continue
        g = None
        if a.mode == "vlm":
            gf = a.ground / f"{sd.name}.ground.json"
            if not gf.exists():
                print("no grounding", sd.name, flush=True)
                continue
            g = json.loads(gf.read_text())
        f.parent.mkdir(parents=True, exist_ok=True)
        print("ok", sd.name, run_scene(sd, base, f, backend, a.mode, g, a.convention, bool(a.text)), flush=True)


if __name__ == "__main__":
    main()
