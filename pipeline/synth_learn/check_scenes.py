"""Leakage check on a generated scene root.

    python -m synth_learn.check_scenes ROOT [ROOT ...] [--fold train|val]

ROOT holds scans/<sid>/gt.json (or is the parent of fold dirs `train/` and `val/`; the fold is then the dir name).
Fails (exit 1) if any item asset_id is in the test or novel pool, in the wrong fold's pool, or in no known pool.
Procedural items (asset_id None) are fine.
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

from .assets import NOVEL_POOL_ASSETS, TEST_POOL_ASSETS, TRAIN_ASSETS, VAL_ASSETS


def check(root: Path, fold: str | None) -> tuple[int, int, Counter, list[str]]:
    allowed = {"train": TRAIN_ASSETS, "val": VAL_ASSETS, None: TRAIN_ASSETS | VAL_ASSETS}[fold]
    n_scenes = n_items = 0
    kinds, bad = Counter(), []
    for f in sorted(root.glob("scans/*/gt.json")):
        n_scenes += 1
        for it in json.loads(f.read_text())["items"]:
            n_items += 1
            kinds[it["source"]] += 1
            a = it.get("asset_id")
            if a is None or a in allowed:
                continue
            why = ("TEST pool" if a in TEST_POOL_ASSETS else "NOVEL pool" if a in NOVEL_POOL_ASSETS
                   else "other fold" if a in TRAIN_ASSETS | VAL_ASSETS else "unknown")
            bad.append(f"{f.parent.name}: {a} ({why})")
    return n_scenes, n_items, kinds, bad


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("roots", nargs="+")
    ap.add_argument("--fold", choices=["train", "val"], default=None)
    args = ap.parse_args()
    fail = False
    for r in map(Path, args.roots):
        folds = [(r, args.fold or (r.name if r.name in ("train", "val") else None))]
        if not (r / "scans").exists():
            folds = [(r / k, k) for k in ("train", "val") if (r / k / "scans").exists()]
        for root, fold in folds:
            ns, ni, kinds, bad = check(root, fold)
            print(f"{root}: fold={fold} scenes={ns} items={ni} kinds={dict(kinds)} violations={len(bad)}")
            for b in bad[:20]:
                print("  VIOLATION", b)
            fail |= bool(bad)
    sys.exit(1 if fail else 0)


if __name__ == "__main__":
    main()
