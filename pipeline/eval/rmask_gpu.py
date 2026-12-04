"""MAIN/realmask: SAM 3 dump of the two real scans for the one-factor-at-a-time diagnosis (docs/REAL_MASKS.md).

    python -m eval.rmask_gpu dump --scans SCAN_DIR [SCAN_DIR ...] --out OUT_DIR [--prompts "a,b,..."]

Same detector, floor, cap, image side and frame order as eval.frozen_gpu.dump_prompts (copied, because that function maps the key "food"
onto the generic phrase "single food item"; here every key is its OWN phrase, so "food" (the phrase of the original real run) and
"single food item" (the plated stack) are both in the dump).  Output: one npz per scan in the foodscan.sam_replay format.
Reads the scans, writes only OUT_DIR.  Nothing under pipeline/foodscan or the frozen_* files is changed.
"""
from __future__ import annotations

import argparse
import json
import os
import time
from pathlib import Path

import numpy as np

SAM_MIN_THRESH, SAM_CAP, SAM_IMAGE_SIDE = 0.05, 60, 1008     # = eval.frozen_config
PROMPTS = ["food", "single food item", "fruit", "kiwi", "sweet potato", "mango", "potato", "kiwi fruit",
           "plate", "bowl", "cup", "fork", "knife", "spoon", "napkin", "phone"]


def dump(scan: Path, prompts: list[str], out: Path, backend) -> float:
    from PIL import Image

    from foodscan.sam_replay import frame_entry
    t = time.time()
    arrs: dict = {}
    idx = {"prompts": list(prompts), "min_thresh": SAM_MIN_THRESH, "image_side": SAM_IMAGE_SIDE, "frames": {}, "mask_source": "sam3",
           "scene": scan.name, "note": "rmask: every key is its own phrase"}
    files = sorted((scan / "rgb").glob("*.jpg"), key=lambda p: int(p.stem))
    for fi, fp in enumerate(files):
        img = Image.open(fp).convert("RGB")
        sc = SAM_IMAGE_SIDE / max(img.size)
        if sc < 1:
            img = img.resize((round(img.width * sc), round(img.height * sc)), Image.BILINEAR)
        st = backend.set_image(img)
        dets = {}
        for p in prompts:
            ms, ss = backend.detect(st, p)
            dets[p] = (np.asarray(ms).astype(bool), np.asarray(ss, np.float32))
        idx["frames"][str(fi)] = frame_entry(prompts, dets, fi, arrs, [img.height, img.width])
        del st
        if fi % 6 == 5:
            from foodscan import segment
            segment._free_gpu()
        if fi % 50 == 0:
            print(f"{scan.name} frame {fi}/{len(files)} {time.time() - t:.0f}s", flush=True)
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_name(out.name + ".tmp.npz")
    np.savez_compressed(tmp, index=np.array(json.dumps(idx)), **arrs)
    os.replace(tmp, out)
    return time.time() - t


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["dump"])
    ap.add_argument("--scans", nargs="+", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--prompts", default=",".join(PROMPTS))
    a = ap.parse_args(argv)
    from foodscan import segment
    backend = segment.Sam3ImageBackend(min_thresh=SAM_MIN_THRESH, cap=SAM_CAP)
    prompts = [p.strip() for p in a.prompts.split(",") if p.strip()]
    for sc in a.scans:
        out = a.out / f"{sc.name}.npz"
        if out.exists():
            print("exists", out)
            continue
        s = dump(sc, prompts, out, backend)
        print("dumped", sc.name, f"{s:.0f}s", len(prompts), "prompts", flush=True)


if __name__ == "__main__":
    main()
