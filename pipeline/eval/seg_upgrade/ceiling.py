"""Ceiling diagnostic (descriptive, dev): are the items an arm frees limited by their masks or by geometry?

    python -m eval.seg_upgrade.ceiling --runs RUNS --ov OV --list LIST --sets s1,.. --ref C1 --arm C4 --gt GTRUNS_ROOT --out FILE.json

"Freed" = scored GT items that are not matched alone under --ref (merged into a blob or missed) and are matched alone under --arm. Per item the strict APE under --arm's masks is
set against the strict APE of the same item in a GT-mask replay (GTRUNS_ROOT/<set>/<scene>.json, cond gt, every kept item owns its GT item; an older code version, so the
numbers are descriptive only). If freed items are about as bad under GT masks, geometry (volume stack, hidden volume), not the mask, limits them. Also reports, over all
items present in all three, the median strict APE of --ref, --arm and the GT-mask replay, and the same median for items clean in both arms.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from eval.honest_metric import ape, scene_rows
from eval.samlift_report import gt_rows
from eval.samprompt_strict_paired import per_item
from eval.sam3_lora.score import expected_scenes, load_strict


def gt_ape(root: Path, sets: list[str], scenes: set[str]) -> dict:
    out = {}
    for scn in scenes:
        s_, f_ = scn.split(":", 1)
        j = json.loads((root / s_ / f"{f_}.json").read_text())
        if "error" in j or not j.get("gt_match"):
            continue
        rows, _ = scene_rows(j, scn)       # GT masks: every kept item owns one GT item, no overlap file needed
        for r in rows:
            out[(scn, r["gid"])] = 100.0 if r["missed"] else float(ape(r["est"], r["vol"]))
    return out


def ceiling(runs: Path, ov: Path, list_file: Path, sets: list[str], ref: str, arm: str, gt_root: Path) -> dict:
    exp = expected_scenes(list_file, sets)
    L = {v: load_strict(runs, v, sets, exp)[0] for v in (ref, arm)}
    d = {v: per_item(L[v], ov, v, require_source=True, require_ov=True) for v in (ref, arm)}
    own = {v: {(scn, g["gid"]): g["status"] == "matched" for scn, j in L[v].items() for g in gt_rows(j, scn)} for v in (ref, arm)}
    gt = gt_ape(gt_root, sets, exp)
    keys = sorted(set(d[ref]) & set(d[arm]) & set(gt))
    freed = [k for k in keys if not own[ref][k] and own[arm][k]]
    clean = [k for k in keys if own[ref][k] and own[arm][k]]
    med = lambda ks, f: float(np.median([f(k) for k in ks])) if ks else None   # noqa: E731
    return {"ref": ref, "arm": arm, "n_items": len(keys), "n_freed": len(freed), "n_clean_both": len(clean),
            "freed": {"strict_ape_ref_median": med(freed, lambda k: d[ref][k][0]), "strict_ape_arm_median": med(freed, lambda k: d[arm][k][0]),
                      "strict_ape_gt_masks_median": med(freed, lambda k: gt[k]),
                      "share_arm_ape_le_20": float(np.mean([d[arm][k][0] <= 20 for k in freed])) if freed else None,
                      "share_gt_masks_ape_le_20": float(np.mean([gt[k] <= 20 for k in freed])) if freed else None},
            "clean_both": {"strict_ape_arm_median": med(clean, lambda k: d[arm][k][0]), "strict_ape_gt_masks_median": med(clean, lambda k: gt[k])},
            "all_items": {"strict_ape_ref_median": med(keys, lambda k: d[ref][k][0]), "strict_ape_arm_median": med(keys, lambda k: d[arm][k][0]),
                          "strict_ape_gt_masks_median": med(keys, lambda k: gt[k])}}


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", type=Path, required=True)
    ap.add_argument("--ov", type=Path, required=True)
    ap.add_argument("--list", type=Path, required=True)
    ap.add_argument("--sets", required=True)
    ap.add_argument("--ref", required=True)
    ap.add_argument("--arm", required=True)
    ap.add_argument("--gt", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args(argv)
    res = ceiling(a.runs, a.ov, a.list, a.sets.split(","), a.ref, a.arm, a.gt)
    a.out.write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
