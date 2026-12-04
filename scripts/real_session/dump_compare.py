#!/usr/bin/env python3
"""Compare two SAM 3 dumps (`eval.samlift_dump` .npz files) of the same scan cell by cell (track MAIN/realready).

    python3 scripts/real_session/dump_compare.py REFERENCE.npz OTHER.npz

A cell is one (frame, prompt) pair.  Prompts are matched BY NAME (the 8B namer can return its names in another order on another GPU, which moves the prompt indices: an index-by-index
comparison then reports differences that are not there).  A cell differs when its detection scores, its mask pixels or its number of detections differ.  Prints one line.
Used for docs/REAL_SESSION_RUN.md section 7: the dump of a scan made on one GPU type against the dump of the same scan made on another, and against a re-run on the same type.
"""
from __future__ import annotations

import json
import sys

import numpy as np


def compare(ref: str, other: str) -> dict:
    a = np.load(ref, allow_pickle=False)
    b = np.load(other, allow_pickle=False)
    ia, ib = json.loads(str(a["index"])), json.loads(str(b["index"]))
    pa, pb = ia["prompts"], ib["prompts"]
    missing = [p for p in pa if p not in pb]
    cells = differ = count_differ = 0
    max_px = 0
    frames = set()
    for f in ia["frames"]:
        for i, name in enumerate(pa):
            if name not in pb:
                continue
            j = pb.index(name)
            sa, sb, ma, mb = f"s_{f}_{i}", f"s_{f}_{j}", f"m_{f}_{i}", f"m_{f}_{j}"
            cells += 1
            in_a, in_b = sa in a.files, sb in b.files
            if in_a != in_b or (in_a and a[sa].shape != b[sb].shape):
                differ += 1
                count_differ += 1
                frames.add(f)
                continue
            if not in_a:
                continue
            if not np.array_equal(a[sa], b[sb]) or not np.array_equal(a[ma], b[mb]):
                differ += 1
                frames.add(f)
                if a[ma].shape == b[mb].shape:
                    max_px = max(max_px, int((a[ma] != b[mb]).sum()))
    return {"cells": cells, "differ": differ, "count_differ": count_differ, "frames_with_a_difference": len(frames), "frames": len(ia["frames"]), "max_differing_mask_pixels_in_a_cell": max_px,
            "prompts_only_in_reference": missing, "same_prompt_order": pa == pb}


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 2:
        print(__doc__)
        return 64
    r = compare(argv[0], argv[1])
    print(f"{argv[1]} against {argv[0]}: {r['differ']} of {r['cells']} (frame, prompt) cells differ ({r['count_differ']} in the number of detections), "
          f"{r['frames_with_a_difference']} of {r['frames']} frames affected, at most {r['max_differing_mask_pixels_in_a_cell']} mask pixels in a cell; same prompt order: {r['same_prompt_order']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
