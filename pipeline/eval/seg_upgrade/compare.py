"""Paired comparison of two arms of the seg-upgrade track (reference vs arm), through the strict benchmark scorer (eval.sam3_lora.score: all its assertions stay on).

    python -m eval.seg_upgrade.compare --ref C0 --arm C1 --list LIST --runs RUNS_ROOT [--ov OV_ROOT] [--sets s1,s2] --out FILE.json

RUNS_ROOT/<arm>/<set>/<scene>.json (eval.samlift_run), OV_ROOT/<arm>/... (eval.samlift_freed overlap --strict; default RUNS_ROOT/../ov). Differences are arm - ref, each
[point, lo95, hi95] (scene-clustered paired bootstrap, seed 0, 10,000 resamples):
  own_item_rate_diff   share of GT items matched alone to a kept item
  paired_median_diff   difference of strict medians (the LoRA track's decision statistic)
  mean_capped_diff     mean over GT items of strict APE (capped at 100) arm - ref
  extra_items_per_scene {ref, arm, diff}  kept items matched to no scored GT item, mean per scene
  dish_total_median    {ref, arm}
v6: --sets v6h --freeze FREEZE.json; the scorer then requires a valid marker for set v6h (commit, adapter sha of adapter arms), else raises. dish_total_median also has "diff" (arm - ref).
If an arm name (before any "_") is in arms.ARMS, the rows' recorded generic prompt must equal that arm's: a C0 replay from a "single food item" dump is refused.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from eval.seg_upgrade.arms import ARMS
from eval.sam3_lora.score import score

DEV_SETS = ["gtrain", "gval", "v3train", "v3val"]


def compare(runs: Path, ov: Path, list_file: Path, sets: list[str], ref: str, arm: str, freeze: Path | None = None) -> dict:
    r = score(runs, ov, list_file, sets, ref, arm, freeze)
    for v in (ref, arm):
        base = v.split("_")[0]
        got = r[v]["meta"].get("generic_prompt")
        if base in ARMS and got is not None and got != ARMS[base]["generic"]:
            raise ValueError(f"arm {v!r}: rows were replayed from a dump with generic prompt {got!r}, the arm needs {ARMS[base]['generic']!r}")
        if base in ARMS and got is None:
            raise ValueError(f"arm {v!r}: rows carry no generic_prompt (dump made before the seg-upgrade harness)")
    t = f"{arm}_minus_{ref}"
    return {
        "ref": ref, "arm": arm, "scenes": r[ref]["scenes"], "n_gt": r[ref]["n_gt_scored"], "paired_items": r["paired_items"], "bootstrap": r["bootstrap"],
        "git_commit": r[ref]["meta"]["git_commit"],
        "own_item_rate": {ref: r[ref]["own_item_rate"], arm: r[arm]["own_item_rate"]},
        "own_item_rate_diff": r[f"paired_own_item_rate_{t}"],
        "strict_median": {ref: r[ref]["strict"], arm: r[arm]["strict"]},
        "paired_median_diff": r[f"paired_strict_{t}"],
        "mean_capped_diff": r[f"paired_mean_capped_{t}"],
        "extra_items_per_scene": {ref: r[ref]["extra_items_per_scene"], arm: r[arm]["extra_items_per_scene"], "diff": r[f"paired_extra_items_{t}"]},
        "extra_items_no_owner_per_scene": {ref: r[ref]["extra_items_no_owner_per_scene"], arm: r[arm]["extra_items_no_owner_per_scene"]},
        "dish_total_median": {ref: r[ref]["dish_total_median_ape"][0], arm: r[arm]["dish_total_median_ape"][0],
                              "diff": r[arm]["dish_total_median_ape"][0] - r[ref]["dish_total_median_ape"][0]},       # arm - ref, point only (no paired interval is defined)
        "dish_total_median_ci": {ref: r[ref]["dish_total_median_ape"], arm: r[arm]["dish_total_median_ape"]},         # [point, lo95, hi95] per arm
        "sets": sets,
        "meta": {ref: r[ref]["meta"], arm: r[arm]["meta"]},      # git_commit (SAM dump), replay_commit, combine_commit, pipeline_version, numerics, weights_sha256, adapter_sha256
        "merged_share_pct": {ref: r[ref]["merged_share_pct"], arm: r[arm]["merged_share_pct"]},
        "missed_pct": {ref: r[ref]["missed_pct"], arm: r[arm]["missed_pct"]},
        "score": r,
    }


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ref", required=True)
    ap.add_argument("--arm", required=True)
    ap.add_argument("--list", type=Path, required=True)
    ap.add_argument("--runs", type=Path, required=True)
    ap.add_argument("--ov", type=Path, default=None)
    ap.add_argument("--sets", default=",".join(DEV_SETS))
    ap.add_argument("--freeze", type=Path, default=None)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args(argv)
    res = compare(a.runs, a.ov or a.runs.parent / "ov", a.list, a.sets.split(","), a.ref, a.arm, a.freeze)
    a.out.write_text(json.dumps(res, indent=1))
    print(json.dumps({k: v for k, v in res.items() if k != "score"}, indent=1))


if __name__ == "__main__":
    main()
