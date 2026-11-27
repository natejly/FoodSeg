"""Arm name -> segmentation / replay config of the main-path segmentation upgrade (docs/superpowers/plans/2026-11-27-seg-upgrade.md).

An arm fixes: the generic prompt ("food" = segment.FOOD, or "single food item"), where the masks come from (adapter: "none" stock | "all" adapter R4 everywhere |
"split" stock masks + adapter as splitter, foodscan.segment.combine_split), and the run_meal segmentation settings (SEG_FIELDS, same names and values as
foodscan.main.SETTINGS). C0 is checked against foodscan.main.SETTINGS and against what main.run passes to run_meal (tests/test_seg_upgrade.py).
Oracle names throughout. CLI: `python -m eval.seg_upgrade.arms C1 kw` prints the JSON for eval.samlift_run --kw; `... dump` prints "<generic> <adapter>".
"""
from __future__ import annotations

import json
import sys

SEG_FIELDS = ("seg_mode", "linker", "merge", "simplify_names", "partition")
_BASE = {"seg_mode": "image", "linker": "covote", "merge": "name", "simplify_names": False, "partition": "columns"}
SINGLE = "single food item"

ARMS: dict[str, dict] = {
    "C0": {**_BASE, "generic": "food", "adapter": "none"},                                  # the current main path
    "C1": {**_BASE, "generic": SINGLE, "adapter": "none", "merge": "none"},                 # prompt config alone (the LoRA benchmark's stock arm)
    "C2": {**_BASE, "generic": SINGLE, "adapter": "none"},                                  # prompt, merge by name
    "C3": {**_BASE, "generic": SINGLE, "adapter": "all", "merge": "none"},                  # adapter everywhere (failed v5)
    "C4": {**_BASE, "generic": SINGLE, "adapter": "split", "merge": "none"},                # hybrid
    "C4m": {**_BASE, "generic": SINGLE, "adapter": "split"},                                # hybrid, merge by name
}


def dump_key(arm: str) -> tuple[str, str]:
    """-> (generic key, source) of the SAM dump an arm replays: ("food"|"single", "stock"|"lora"|"split"). "split" is built from the stock and lora dumps."""
    a = ARMS[arm]
    return ("food" if a["generic"] == "food" else "single", {"none": "stock", "all": "lora", "split": "split"}[a["adapter"]])


def replay_kw(arm: str) -> dict:
    """Keyword arguments for run_meal.run (via eval.samlift_run --kw). simplify_names is a segment_scan parameter that run_meal does not expose (default False)."""
    return {k: ARMS[arm][k] for k in ("seg_mode", "linker", "merge", "partition")}


if __name__ == "__main__":
    arm, what = sys.argv[1], sys.argv[2]
    print(json.dumps(replay_kw(arm)) if what == "kw" else " ".join(dump_key(arm)))
