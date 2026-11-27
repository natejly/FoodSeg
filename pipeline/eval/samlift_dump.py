"""Run SAM 3 ONCE per scene and cache every raw detection, so the rest of run_meal can be replayed on CPU (foodscan.sam_replay).

    python -m eval.samlift_dump SCENE_DIR [...] --out ROOT [--list LISTFILE] [--min-thresh 0.05] [--seed N] [--deadline-min M]

Per scene ROOT/<scene>.npz (ROOT/<set>/<scene>.npz for scenes from --list) (see foodscan.sam_replay): for every rgb frame (sorted, resized exactly as segment_scan's `go`, image_side 1008) and every
prompt the score-sorted detections (cap 60) above min-thresh.  Prompts: "food", the scene's ORACLE item names (unique names with id < 252 of
gt/masks/instances.json, unsimplified, as runmeal_learned_run cond sam), segment.CONTAINER_PROMPTS, CLUTTER_PROMPTS, plus sauce / food item / plate / bowl.
No GT other than the oracle names.  Resumable (existing file skipped, tmp + os.replace) and work-stealing safe (eval.runmeal_learned_run.claim).
LISTFILE lines: `<set>\t<scene dir>`.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import time
import traceback
from pathlib import Path

import numpy as np
from PIL import Image

from eval.runmeal_learned_run import claim
from foodscan import segment
from foodscan.sam_replay import frame_entry

EXTRA_PROMPTS = ("sauce", "food item", "plate", "bowl")
IMAGE_SIDE = 1008


def prompts_for(sd: Path) -> list[str]:
    inst = json.loads((sd / "gt/masks/instances.json").read_text())
    names = sorted({v["name"] for k, v in inst.items() if int(k) < 252})
    out: list[str] = []
    for p in [segment.FOOD, *segment.prompt_names(names, 0, False), *segment.CONTAINER_PROMPTS,
              *segment.CLUTTER_PROMPTS, *EXTRA_PROMPTS]:
        if p not in out:
            out.append(p)
    return out


def dump_scene(sd: Path, out: Path, backend, min_thresh: float, meta: dict | None = None) -> float:
    t = time.time()
    prompts = prompts_for(sd)
    files = sorted((sd / "rgb").glob("*.jpg"), key=lambda p: int(p.stem))
    arrs, idx = {}, {"prompts": prompts, "min_thresh": min_thresh, "image_side": IMAGE_SIDE, "frames": {}, **(meta or {})}
    for fi, f in enumerate(files):
        img = Image.open(f).convert("RGB")
        sc = IMAGE_SIDE / max(img.size)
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
            segment._free_gpu()
    tmp = out.with_name(out.name + ".tmp.npz")
    np.savez_compressed(tmp, index=np.array(json.dumps(idx)), **arrs)
    os.replace(tmp, out)
    return time.time() - t


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("scenes", nargs="*", type=Path)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--list", type=Path, default=None)
    ap.add_argument("--min-thresh", type=float, default=0.05)
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--deadline-min", type=float, default=None)
    a = ap.parse_args(argv)
    scenes = [("", d) for d in a.scenes]
    if a.list:
        scenes += [(ln.split("\t")[0], Path(ln.split("\t")[1])) for ln in a.list.read_text().splitlines() if ln.strip()]
    if a.seed is not None:
        import random
        random.Random(a.seed).shuffle(scenes)
    backend, t0 = None, time.time()
    for sset, sd in scenes:
        f = a.out / sset / f"{sd.name}.npz"
        if f.exists():
            continue
        if a.deadline_min and (time.time() - t0) / 60 > a.deadline_min:
            print("deadline reached", flush=True)
            break
        if not claim(a.out, "dump", f"{sset}_{sd.name}"):
            continue
        try:
            f.parent.mkdir(parents=True, exist_ok=True)
            if backend is None:
                backend = segment.Sam3ImageBackend(min_thresh=a.min_thresh, cap=60)
            print("ok", sd.name, f"{dump_scene(sd, f, backend, a.min_thresh):.0f}s", flush=True)
        except Exception:                                                                 # noqa: BLE001
            print("FAIL", sd.name, flush=True)
            traceback.print_exc()
        shutil.rmtree(a.out / ".claim" / "dump" / f"{sset}_{sd.name}", ignore_errors=True)


if __name__ == "__main__":
    main()
