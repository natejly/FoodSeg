"""Replay the naming rules (segment.name_generic / relative_names) + run_meal on saved SAM 3 masks of a real scan (CPU).

    python -m eval.real_rename_replay SCAN_DIR MASKS_DIR OUT.json --prompts "kiwi,sweet potato" [--volume plane|auto] [--view VIEW_DIR]
MASKS_DIR = a masks/ folder whose instances.json carries name_px (a finished --segment run). The scan is symlinked into VIEW_DIR (own
masks/ and lift.npz), instance names are re-chosen from name_px, then run_meal runs without SAM."""
from __future__ import annotations

import argparse
import json
import os
import shutil
from pathlib import Path


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("scan", type=Path)
    ap.add_argument("masks", type=Path)
    ap.add_argument("out", type=Path)
    ap.add_argument("--prompts", required=True)
    ap.add_argument("--volume", default="plane")
    ap.add_argument("--view", type=Path, required=True)
    a = ap.parse_args()
    from foodscan import run_meal as rm
    from foodscan.segment import FOOD, _choose_name, name_generic
    prompts = [p.strip() for p in a.prompts.split(",")]
    v = a.view
    v.mkdir(parents=True, exist_ok=True)
    for n in ("rgb", "depth", "conf", "frames.jsonl", "meta.json"):
        if not (v / n).exists():
            os.symlink((a.scan / n).resolve(), v / n)
    shutil.rmtree(v / "masks", ignore_errors=True)
    shutil.copytree(a.masks, v / "masks", ignore=shutil.ignore_patterns("raw"))
    (v / "lift.npz").unlink(missing_ok=True)
    ij = v / "masks" / "instances.json"
    meta = json.loads(ij.read_text())
    for m in meta.values():                                 # names as chosen before relative_names / name_generic (per-instance majority)
        m["name"] = _choose_name(m.get("name_px") or {})
        m.pop("name_source", None)
    name_generic(meta, prompts)
    ij.write_text(json.dumps(meta))
    res = rm._run(v, names=prompts, segment=False, nutrition=False, volume=a.volume, carve_legacy=True)
    res["rename"] = {k: {"name": m["name"], "source": m.get("name_source"), "candidates": m.get("name_candidates")} for k, m in meta.items()}
    a.out.write_text(json.dumps(res, indent=1, default=float))
    for it in res["items"]:
        print(it["id"], it["name"], round(it.get("mass_g") or 0, 1), "g", round(it["volume_envelope_ml"], 1), "mL", it.get("kcal"))


if __name__ == "__main__":
    main()
