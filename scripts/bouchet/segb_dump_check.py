"""Verify SAM 3 dumps contain the prompts the replay needs.

    python segb_dump_check.py --dump ROOT/food_stock --list LIST [--expect-generic food|"single food item"]

Per scene: prompts include "food" key, every oracle item name (gt/masks/instances.json, id < 252, as written, unsimplified),
plate/bowl/cup/fork/knife/spoon/napkin/phone; min_thresh <= 0.1; one frame entry per rgb jpg; generic_prompt as expected.
Exit code 1 if any scene fails.
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np

NEED = ["food", "plate", "bowl", "cup", "fork", "knife", "spoon", "napkin", "phone"]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dump", required=True)
    ap.add_argument("--list", required=True)
    ap.add_argument("--expect-generic", default=None)
    a = ap.parse_args()
    bad = 0
    for ln in Path(a.list).read_text().splitlines():
        if not ln.strip():
            continue
        sset, d = ln.split("\t")
        sd = Path(d)
        f = Path(a.dump) / sset / f"{sd.name}.npz"
        if not f.exists():
            print(sd.name, "NO DUMP"); bad += 1; continue
        idx = json.loads(str(np.load(f, allow_pickle=False)["index"]))
        inst = json.loads((sd / "gt/masks/instances.json").read_text())
        names = sorted({v["name"] for k, v in inst.items() if int(k) < 252})
        miss = [p for p in NEED + names if p not in idx["prompts"]]
        nrgb = len(list((sd / "rgb").glob("*.jpg")))
        probs = []
        if miss:
            probs.append(f"missing prompts {miss}")
        if idx["min_thresh"] > 0.1:
            probs.append(f"min_thresh {idx['min_thresh']}")
        if len(idx["frames"]) != nrgb:
            probs.append(f"{len(idx['frames'])} frames vs {nrgb} rgb")
        if a.expect_generic and idx.get("generic_prompt") != a.expect_generic:
            probs.append(f"generic_prompt {idx.get('generic_prompt')!r}")
        # detections of the generic key actually present?
        gdet = sum(fr["dets"].get("food", 0) for fr in idx["frames"].values())
        print(sd.name, "OK" if not probs else "FAIL " + "; ".join(probs), f"| generic={idx.get('generic_prompt')!r} min_thresh={idx['min_thresh']} "
              f"frames={len(idx['frames'])} n_prompts={len(idx['prompts'])} generic_dets={gdet} oracle={names}")
        bad += bool(probs)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
