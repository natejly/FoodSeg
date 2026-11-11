"""Real run_meal with SAM 3 pipeline masks (GPU) on synth scenes; keeps the masks for the harness-gap swaps.

    python -m eval.synthstack_sam SCENE_DIR [...] --out ROOT

Per scene: ROOT/scans/<scene>/{masks (GT, downscaled), masks_sam (SAM 3 output), result_sam.json}. run_meal(segment=True, names = the scene's oracle item names (unique),
volume='auto', no container, poses='arkit', fuse stride 2: the shipped run_meal defaults of the snapshot). Item ids in result_sam.json are SAM ids, not GT ids:
the report matches them to GT items by the labels of the fused points (see eval.synthstack_match).
"""
from __future__ import annotations

import argparse
import json
import time
import traceback
from pathlib import Path

from eval.errbudget_synth_runmeal import setup


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("scenes", nargs="+", type=Path)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    from foodscan.run_meal import run
    for sd in a.scenes:
        t = time.time()
        cl = a.out / "scans" / sd.name
        if (cl / "result_sam.json").exists():
            continue
        try:
            setup(sd, cl)
            inst = json.loads((sd / "gt/masks/instances.json").read_text())
            names = sorted({v["name"] for k, v in inst.items() if int(k) < 252})
            res = run(cl, container=None, masks_dir=cl / "masks_sam", names=names, nutrition=False, poses="arkit", volume="auto", segment=True, pose_refine=False, support_local=False, dish_surface="off", fuse_stride=2, fuse_min_conf=2)
            (cl / "result_sam.json").write_text(json.dumps(res, indent=1, default=float))
            print("ok", sd.name, len(res.get("items", [])), f"{time.time() - t:.0f}s", flush=True)
        except Exception:                                                                 # noqa: BLE001
            print("FAIL", sd.name, flush=True)
            traceback.print_exc()


if __name__ == "__main__":
    main()
