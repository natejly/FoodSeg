"""splatfuse stage B helper: for a seg arm (masks = seg), write `<RUNS>/<scene>.lift.npz` with `lift_label` = the arm's per-point instance labels (they live on the SAME cloud as the baseline lift) so that
`eval.sp2_names eval --field <P0 field> --runs RUNS` reads this arm's partition.  The run JSONs are copied as they are.  `instances` is empty (no per-pixel name votes: the arm's own names come
from `label_names` of the run JSON, set by volseg_run from the seg.json).

    python -m eval.splat_b_fixlift --runs OUT/TAG/B/segbench --segs SEGDIR --dst DIR --list LIST
"""
from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

import numpy as np


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", type=Path, required=True)
    ap.add_argument("--segs", type=Path, required=True)
    ap.add_argument("--dst", type=Path, required=True)
    ap.add_argument("--list", type=Path, required=True)
    a = ap.parse_args(argv)
    a.dst.mkdir(parents=True, exist_ok=True)
    for ln in a.list.read_text().splitlines():
        if not ln.strip():
            continue
        sc = Path(ln.split("\t")[1].strip()).name
        j, z = a.runs / f"{sc}.json", a.segs / f"{sc}.seg.npz"
        if not j.exists() or not z.exists():
            continue
        s = np.load(z)
        shutil.copyfile(j, a.dst / f"{sc}.json")
        np.savez_compressed(a.dst / f"{sc}.lift.npz", xyz=s["xyz"], lift_label=s["label"].astype(np.int32), instances=np.array("{}"), concepts=np.array("{}"))


if __name__ == "__main__":
    main()
