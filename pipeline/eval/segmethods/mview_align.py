"""Per-scene translation alignment of a method's own <scene>.seg.npz (or lift.npz) into the GT frame, as eval.segbench_anatomy does for lift runs.

    python -m eval.segmethods.mview_align --pred DIR --scenes LIST --manifest M --out DIR2

Uses eval.segbench_anatomy.fit_shift (GT cloud -> predicted cloud translation-only ICP; GT is used for evaluation only, never inference), writes
DIR2/<scene>.seg.npz (cloud moved by -shift, labels unchanged, names kept) and DIR2/shifts.json (per-scene shift vector and norm in mm).
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from eval import segbench_score as SB
from eval.segbench_anatomy import fit_shift


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--pred", required=True)
    ap.add_argument("--scenes", required=True)
    ap.add_argument("--manifest", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    man = SB.load_manifest(a.manifest)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    shifts = {}
    for s in SB.parse_scenes(a.scenes):
        pred = SB.load_pred(a.pred, s)
        if pred is None:
            print("no pred", s)
            continue
        gt = SB.load_gt(Path(man[s]["scan_dir"]), False)
        sh = fit_shift(gt["xyz"], gt["label"], pred["xyz"])
        shifts[s] = {"shift_m": [float(x) for x in sh], "norm_mm": float(np.linalg.norm(sh) * 1000)}
        SB.save_seg(out / s, {"xyz": pred["xyz"] - sh.astype(np.float32), "label": pred["label"], "instances": pred.get("instances") or {}})
    (out / "shifts.json").write_text(json.dumps(shifts, indent=1))
    print("median shift mm", float(np.median([v["norm_mm"] for v in shifts.values()])) if shifts else None)


if __name__ == "__main__":
    main()
