"""samprompt2 P7: aggregate the sweep shards (eval.sp2_filter sweep), rank configs by clean_share - 0.5 x FP masks per item (pre-declared), print table.

    python -m eval.sp2_sweep_report --res DIR [--top 3]
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from eval import sp2_metrics2d as M


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--res", type=Path, required=True)
    ap.add_argument("--top", type=int, default=3)
    ap.add_argument("--boot", type=int, default=1000)
    a = ap.parse_args(argv)
    cfgs: dict = {}
    for f in sorted(a.res.glob("sweep_*.json")):
        for k, sc in json.loads(f.read_text()).items():
            cfgs.setdefault(k, {}).update(sc)
    rows = []
    for k, sc in cfgs.items():
        s = sorted(sc)
        clean = M.ratio(sc, s, "clean", "items")
        fp = M.ratio(sc, s, "masks_fp", "items")
        rows.append((clean - 0.5 * fp, k, clean, fp, M.ratio(sc, s, "iou_sum", "items"), M.ratio(sc, s, "missed", "items"), M.ratio(sc, s, "n_wrong", ("n_right", "n_wrong")),
                     M.ratio(sc, s, "det_wrong", "ndet"), len(s)))
    rows.sort(reverse=True)
    print("| rank | config | criterion | clean | FP/item | mean IoU | missed | name wrong-area | det wrong-major | scenes |\n|---|---|---|---|---|---|---|---|---|---|")
    for i, r in enumerate(rows):
        if i < 12 or "supp" in r[1] or r[1] == json.dumps({"gmin": 0.3, "nmin": 0.2, "nms": None}, sort_keys=True):
            print(f"| {i + 1} | `{r[1]}` | {r[0]:.4f} | {r[2]:.4f} | {r[3]:.4f} | {r[4]:.4f} | {r[5]:.4f} | {r[6]:.3f} | {r[7]:.3f} | {r[8]} |")
    print("\nTOP", [r[1] for r in rows[:a.top]])


if __name__ == "__main__":
    main()
